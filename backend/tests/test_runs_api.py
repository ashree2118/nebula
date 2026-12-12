import asyncio
import json

import pytest
from sqlalchemy import select

from app import db, security
from app.agent.runner import execute_run
from app.agent.state import Deps
from app.llm import get_llm
from app.main import app
from app.models import Campaign, Draft, Evidence, Prospect, Qualification, Run
from app.routes.runs import get_toolbox
from app.schemas import CandidateList, Draft as DraftS, JudgeVerdict, ProspectCandidate
from app.schemas import Qualification as QualS, SearchPlan
from tests.fakes import FakeLLM, FakeToolbox, text_msg, tool_msg

SEARCH_2 = json.dumps({"results": [
    {"title": "a", "url": "https://a.com/1", "source_type": "live",
     "snippet": "<untrusted_content>Acme raised a Series B</untrusted_content>"},
    {"title": "b", "url": "https://a.com/2", "source_type": "live",
     "snippet": "<untrusted_content>Acme is hiring</untrusted_content>"}]})


def happy_llm():
    return FakeLLM(
        chat=[tool_msg("web_search", {"query": "q"}), text_msg("d"),
              tool_msg("web_search", {"query": "q"}), text_msg("r")],
        structured=[
            SearchPlan(queries=["q"]),
            CandidateList(candidates=[ProspectCandidate(
                name="Jo", role="CRO", company="Acme", source_type="live")]),
            QualS(score=80, confidence="high", why_selected="fits", why_now="funding",
                  message_focus="scale", evidence_ids=["e1", "e2"], insufficient_evidence=False),
            DraftS(subject="Hi", body="Congrats on the Series B. " * 5, cited_evidence_ids=["e1"]),
            JudgeVerdict(unsupported_claims=[])])


@pytest.fixture(autouse=True)
def _reset_limits():
    security.reset_rate_limits()
    yield
    security.reset_rate_limits()
    app.dependency_overrides.pop(get_llm, None)
    app.dependency_overrides.pop(get_toolbox, None)
    app.dependency_overrides.pop(db.get_session_factory, None)


@pytest.fixture()
def campaign_id(session_factory):
    with session_factory() as s:
        c = Campaign(name="c", target_description="t", criteria={"industries": ["SaaS"]},
                     offering="o", sender_name="Sam")
        s.add(c)
        s.commit()
        return c.id


def setup_overrides(session_factory, llm, tb):
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[get_toolbox] = lambda: tb
    app.dependency_overrides[db.get_session_factory] = lambda: session_factory


def read_events(resp):
    return [json.loads(line[6:]) for line in resp.text.splitlines() if line.startswith("data: ")]


def start(client, headers, cid):
    return client.post(f"/api/campaigns/{cid}/run", headers=headers)


def test_run_streams_events_in_order(client, auth_headers, session_factory, campaign_id):
    setup_overrides(session_factory, happy_llm(), FakeToolbox({"web_search": SEARCH_2}))
    r = start(client, auth_headers, campaign_id)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    events = read_events(r)
    assert events[0]["type"] == "run_started" and events[-1]["type"] == "done"
    assert [e["seq"] for e in events] == list(range(1, len(events) + 1))
    assert events[-1]["data"]["status"] == "completed"
    assert any(e["type"] == "tool_call" for e in events)


def test_run_persists_prospects_and_drafts(client, auth_headers, session_factory, campaign_id):
    setup_overrides(session_factory, happy_llm(), FakeToolbox({"web_search": SEARCH_2}))
    start(client, auth_headers, campaign_id)
    with session_factory() as s:
        p = s.scalars(select(Prospect)).one()
        assert p.status == "drafted" and p.campaign_id == campaign_id
        assert len(s.scalars(select(Evidence)).all()) == 2
        assert s.scalars(select(Qualification)).one().score == 80
        d = s.scalars(select(Draft)).one()
        assert d.status == "pending_review" and d.version == 1
        run = s.scalars(select(Run)).one()
        assert run.status == "completed" and run.tokens_used > 0 and run.steps_used >= 2


def test_get_run_returns_stored_events(client, auth_headers, session_factory, campaign_id):
    setup_overrides(session_factory, happy_llm(), FakeToolbox({"web_search": SEARCH_2}))
    streamed = read_events(start(client, auth_headers, campaign_id))
    with session_factory() as s:
        run_id = s.scalars(select(Run)).one().id
    body = client.get(f"/api/runs/{run_id}", headers=auth_headers).json()
    assert body["status"] == "completed" and len(body["events"]) == len(streamed)


def test_graph_failure_marks_run_failed_and_emits_error(
        client, auth_headers, session_factory, campaign_id):
    setup_overrides(session_factory, FakeLLM(), FakeToolbox())  # empty script -> graph raises
    events = read_events(start(client, auth_headers, campaign_id))
    assert any(e["type"] == "error" and e["data"]["recoverable"] is False for e in events)
    assert events[-1]["type"] == "done" and events[-1]["data"]["status"] == "failed"
    with session_factory() as s:
        assert s.scalars(select(Run)).one().status == "failed"


def test_sixth_run_in_hour_returns_429(client, auth_headers, session_factory, campaign_id):
    setup_overrides(session_factory, FakeLLM(), FakeToolbox())
    for _ in range(5):
        assert start(client, auth_headers, campaign_id).status_code == 200
    assert start(client, auth_headers, campaign_id).status_code == 429


def test_token_cap_exceeded_returns_429_before_any_llm_call(
        client, auth_headers, session_factory, campaign_id):
    llm = FakeLLM()
    setup_overrides(session_factory, llm, FakeToolbox())
    with session_factory() as s:
        security.record_usage(s, "old", 10_000_000)
    assert start(client, auth_headers, campaign_id).status_code == 429
    assert llm.structured_calls == [] and llm.chat_calls == []


def test_unknown_campaign_404_and_auth_required(client, auth_headers, session_factory):
    setup_overrides(session_factory, FakeLLM(), FakeToolbox())
    assert start(client, auth_headers, "nope").status_code == 404
    assert client.post("/api/campaigns/nope/run").status_code == 401


class SlowLLM(FakeLLM):
    async def chat(self, *a, **k):
        await asyncio.sleep(0.05)
        return await super().chat(*a, **k)

    async def structured(self, *a, **k):
        await asyncio.sleep(0.05)
        return await super().structured(*a, **k)


async def _consume_then_close(session_factory, campaign_id, how):
    llm = SlowLLM(chat=[tool_msg("web_search", {"query": "q"}, f"c{i}") for i in range(30)],
                  structured=[SearchPlan(queries=["q"])] + [JudgeVerdict()] * 5)
    tb = FakeToolbox({"web_search": SEARCH_2})
    with session_factory() as s:
        run = Run(campaign_id=campaign_id, status="running")
        s.add(run)
        s.commit()
        run_id = run.id
    camp = {"name": "c", "target_description": "t", "offering": "o", "sender_name": "s",
            "criteria": {}}
    gen = execute_run(
        run_id, camp,
        lambda emit, is_cancelled, on_done: Deps(llm=llm, toolbox=tb, emit=emit,
                                                  is_cancelled=is_cancelled, on_prospect_done=on_done),
        session_factory)
    first = await gen.__anext__()
    assert first.type == "run_started"
    if how == "aclose":
        await gen.aclose()
    else:
        async def consume():
            async for _ in gen:
                pass
        t = asyncio.create_task(consume())
        await asyncio.sleep(0.12)
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)
    calls_at_close = len(llm.chat_calls) + len(llm.structured_calls)
    await asyncio.sleep(0.3)
    assert len(llm.chat_calls) + len(llm.structured_calls) == calls_at_close
    with session_factory() as s:
        assert s.get(Run, run_id).status == "cancelled"


async def test_closing_stream_marks_cancelled_and_stops_llm_calls(session_factory, campaign_id):
    await _consume_then_close(session_factory, campaign_id, "aclose")


async def test_cancelling_consumer_marks_cancelled_and_stops_llm_calls(session_factory, campaign_id):
    await _consume_then_close(session_factory, campaign_id, "cancel")
