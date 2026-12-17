import json

import pytest
from sqlalchemy import select

from app import db, security
from app.llm import get_llm
from app.main import app
from app.models import ActivityEvent, Campaign, Draft, Evidence, Prospect, Qualification, UsageLog
from app.schemas import Draft as DraftS, JudgeVerdict
from tests.fakes import FakeLLM

CAMPAIGN_BODY = {
    "name": "Q1 SaaS", "target_description": "SaaS CROs",
    "criteria": {"industries": ["SaaS"], "roles": ["CRO"], "company_size": "50-200",
                 "geography": "US"},
    "offering": "AI analytics", "sender_name": "Sam"}


@pytest.fixture(autouse=True)
def _cleanup():
    yield
    for dep in (get_llm, db.get_session_factory):
        app.dependency_overrides.pop(dep, None)


@pytest.fixture()
def seeded(session_factory):
    """One campaign with one drafted prospect (2 evidence, qualification, draft v1)."""
    with session_factory() as s:
        c = Campaign(name="c", target_description="t", criteria={}, offering="AI analytics",
                     sender_name="Sam")
        s.add(c)
        s.flush()
        p = Prospect(campaign_id=c.id, name="Jo", role="CRO", company="Acme",
                     source_type="live", status="drafted")
        s.add(p)
        s.flush()
        s.add_all([Evidence(prospect_id=p.id, ref="e1", source_type="live", url="https://a.com/1",
                            snippet="Acme raised a Series B"),
                   Evidence(prospect_id=p.id, ref="e2", source_type="live", url="https://a.com/2",
                            snippet="Acme is hiring")])
        s.add(Qualification(prospect_id=p.id, score=80, confidence="high", why_selected="fits",
                            why_now="funding", message_focus="scale", evidence_ids=["e1", "e2"],
                            insufficient_evidence=False))
        d = Draft(prospect_id=p.id, version=1, subject="Hi", body="Original body",
                  cited_evidence_ids=["e1"], status="pending_review")
        s.add(d)
        s.commit()
        return {"campaign": c.id, "prospect": p.id, "draft": d.id}


def test_create_and_list_campaign(client, auth_headers):
    r = client.post("/api/campaigns", json=CAMPAIGN_BODY, headers=auth_headers)
    assert r.status_code == 200 and r.json()["name"] == "Q1 SaaS"
    cid = r.json()["id"]
    assert [c["id"] for c in client.get("/api/campaigns", headers=auth_headers).json()] == [cid]
    assert client.get(f"/api/campaigns/{cid}", headers=auth_headers).json()["offering"] == "AI analytics"
    assert client.get("/api/campaigns/nope", headers=auth_headers).status_code == 404


def test_create_campaign_validation(client, auth_headers):
    bad = {**CAMPAIGN_BODY, "name": ""}
    assert client.post("/api/campaigns", json=bad, headers=auth_headers).status_code == 422


def test_prospect_detail_includes_evidence_and_draft(client, auth_headers, seeded):
    rows = client.get(f"/api/campaigns/{seeded['campaign']}/prospects", headers=auth_headers).json()
    assert len(rows) == 1
    p = rows[0]
    assert p["qualification"]["score"] == 80 and len(p["evidence"]) == 2
    assert p["latest_draft"]["body"] == "Original body" and p["source_type"] == "live"
    one = client.get(f"/api/prospects/{seeded['prospect']}", headers=auth_headers).json()
    assert one["id"] == seeded["prospect"]


def test_edit_then_approve_keeps_edited_text(client, auth_headers, seeded):
    did = seeded["draft"]
    r = client.patch(f"/api/drafts/{did}", json={"subject": "New", "body": "Edited body"},
                     headers=auth_headers)
    assert r.status_code == 200
    assert client.post(f"/api/drafts/{did}/approve", headers=auth_headers).json()["status"] == "approved"
    p = client.get(f"/api/prospects/{seeded['prospect']}", headers=auth_headers).json()
    assert p["latest_draft"]["body"] == "Edited body" and p["latest_draft"]["subject"] == "New"
    assert p["latest_draft"]["status"] == "approved"


def test_edit_rejects_empty_body(client, auth_headers, seeded):
    r = client.patch(f"/api/drafts/{seeded['draft']}", json={"subject": "x", "body": " "},
                     headers=auth_headers)
    assert r.status_code == 422


def test_cannot_approve_twice_409(client, auth_headers, seeded):
    did = seeded["draft"]
    assert client.post(f"/api/drafts/{did}/approve", headers=auth_headers).status_code == 200
    assert client.post(f"/api/drafts/{did}/approve", headers=auth_headers).status_code == 409


def test_cannot_approve_rejected_409(client, auth_headers, seeded):
    did = seeded["draft"]
    assert client.post(f"/api/drafts/{did}/reject", headers=auth_headers).status_code == 200
    assert client.post(f"/api/drafts/{did}/approve", headers=auth_headers).status_code == 409


def test_cannot_edit_after_approval_409(client, auth_headers, seeded):
    did = seeded["draft"]
    client.post(f"/api/drafts/{did}/approve", headers=auth_headers)
    r = client.patch(f"/api/drafts/{did}", json={"subject": "s", "body": "b"}, headers=auth_headers)
    assert r.status_code == 409


def test_mark_sent_requires_approved(client, auth_headers, seeded, session_factory):
    did = seeded["draft"]
    assert client.post(f"/api/drafts/{did}/mark-sent", headers=auth_headers).status_code == 409
    client.post(f"/api/drafts/{did}/approve", headers=auth_headers)
    assert client.post(f"/api/drafts/{did}/mark-sent", headers=auth_headers).json()["status"] == "sent"
    with session_factory() as s:
        kinds = [e.kind for e in s.scalars(select(ActivityEvent).order_by(ActivityEvent.created_at))]
    assert kinds == ["approved", "sent"]


def test_approve_writes_activity_event(client, auth_headers, seeded):
    client.post(f"/api/drafts/{seeded['draft']}/approve", headers=auth_headers)
    rows = client.get("/api/activity", headers=auth_headers).json()
    assert rows[0]["kind"] == "approved" and rows[0]["company"] == "Acme" and rows[0]["name"] == "Jo"


def test_approvals_lists_only_pending(client, auth_headers, seeded):
    items = client.get("/api/approvals", headers=auth_headers).json()
    assert len(items) == 1 and items[0]["draft"]["id"] == seeded["draft"]
    assert items[0]["prospect"]["name"] == "Jo" and items[0]["score"] == 80
    client.post(f"/api/drafts/{seeded['draft']}/reject", headers=auth_headers)
    assert client.get("/api/approvals", headers=auth_headers).json() == []


def test_reset_clears_data_but_keeps_usage(client, auth_headers, seeded, session_factory):
    with session_factory() as s:
        security.record_usage(s, "r", 123)
    assert client.post("/api/admin/reset", headers=auth_headers).status_code == 200
    with session_factory() as s:
        assert s.scalars(select(Campaign)).all() == [] and s.scalars(select(Prospect)).all() == []
        assert len(s.scalars(select(UsageLog)).all()) == 1
    assert client.get("/api/campaigns", headers=auth_headers).json() == []


def test_redraft_creates_new_version_and_rejects_old(client, auth_headers, seeded, session_factory):
    llm = FakeLLM(structured=[
        DraftS(subject="Fresh", body="Congrats on the Series B. " * 5, cited_evidence_ids=["e1"]),
        JudgeVerdict()])
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[db.get_session_factory] = lambda: session_factory
    r = client.post(f"/api/prospects/{seeded['prospect']}/redraft",
                    json={"instruction": "shorter"}, headers=auth_headers)
    assert r.status_code == 200
    events = [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]
    assert events[-1]["type"] == "done" and events[-1]["data"]["status"] == "completed"
    assert "shorter" in llm.structured_calls[0][1][1]["content"]
    with session_factory() as s:
        drafts = s.scalars(select(Draft).order_by(Draft.version)).all()
    assert [(d.version, d.status) for d in drafts] == [(1, "rejected"), (2, "pending_review")]


def test_redraft_blocked_once_draft_approved(client, auth_headers, seeded, session_factory):
    client.post(f"/api/drafts/{seeded['draft']}/approve", headers=auth_headers)
    llm = FakeLLM()
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[db.get_session_factory] = lambda: session_factory
    r = client.post(f"/api/prospects/{seeded['prospect']}/redraft", json={}, headers=auth_headers)
    assert r.status_code == 409 and llm.structured_calls == []


def test_seed_demo_loads_sample_campaign_once(client, auth_headers):
    assert client.post("/api/admin/seed-demo", headers=auth_headers).status_code == 200
    camps = client.get("/api/campaigns", headers=auth_headers).json()
    assert [c["name"] for c in camps] == ["Heads of Sales at B2B SaaS"]
    prospects = client.get(f"/api/campaigns/{camps[0]['id']}/prospects", headers=auth_headers).json()
    by_name = {p["name"]: p for p in prospects}
    assert by_name["Maya Okafor"]["status"] == "skipped_insufficient"
    assert by_name["Maya Okafor"]["latest_draft"] is None
    assert by_name["Omar Haddad"]["latest_draft"]["status"] == "pending_review"
    assert len(client.get("/api/approvals", headers=auth_headers).json()) == 1
    # idempotent: a second call must not duplicate anything
    client.post("/api/admin/seed-demo", headers=auth_headers)
    assert len(client.get("/api/campaigns", headers=auth_headers).json()) == 1


def test_seed_demo_requires_auth(client):
    assert client.post("/api/admin/seed-demo").status_code == 401


def test_successful_redraft_clears_a_draft_failed_prospect_status(client, auth_headers, seeded, session_factory):
    with session_factory() as s:
        s.get(Prospect, seeded["prospect"]).status = "draft_failed"
        s.commit()
    llm = FakeLLM(structured=[
        DraftS(subject="Fresh", body="Congrats on the Series B. " * 5, cited_evidence_ids=["e1"]),
        JudgeVerdict()])
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[db.get_session_factory] = lambda: session_factory
    assert client.post(f"/api/prospects/{seeded['prospect']}/redraft", json={}, headers=auth_headers).status_code == 200
    with session_factory() as s:
        assert s.get(Prospect, seeded["prospect"]).status == "drafted"
