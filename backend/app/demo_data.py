"""Sample data so a first-time visitor has something to look at. No LLM or network calls.

Maya Okafor's run follows a recorded live run of 2026-12-15 (see docs/test-results.md): the campaign inputs,
the sequence of tool calls and queries, 15,306 tokens, score 80 / medium, flagged insufficient evidence, no draft.
Not retained from that run and therefore reconstructed: tool-result previews, evidence snippets, why_now.

Omar Haddad's qualification and draft are HAND-WRITTEN sample content, not agent output. His evidence is real
seed data (app/seed/seed_data.json).
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models

CAMPAIGN_NAME = "Heads of Sales at B2B SaaS"
NOT_KEPT = "(result not retained from the original run)"
SEARCHES = [
    "VP of Sales appointed fast-growing SaaS startup funding round announcement",
    "Lumenstack SaaS news hiring funding",
    'Lumenstack "press release"',
    "lumenstack.io funding",
    "Lumenstack SaaS hiring VP Sales Maya Okafor news",
    "Lumenstack funding round 2024",
    'Lumenstack "Maya Okafor"',
]
MAYA = {"index": 0, "name": "Maya Okafor", "company": "Lumenstack", "role": "VP Sales", "source_type": "seed"}

OMAR_SUBJECT = "Nimbus Ledger's DACH expansion"
OMAR_BODY = """Hi Omar,

I saw that Nimbus Ledger has completed its SOC 2 Type II audit and has just expanded into the DACH market through a new reseller. A new region usually means onboarding partner reps while keeping the existing team's pipeline visible.

We build AI-powered sales analytics that show where deals stall and which reps and partners need help, without anyone building reports by hand. It may be useful as DACH volume starts to come through the reseller.

Would a 20-minute call next week be worth your time?

Best,
Anushree"""


def _run_events(run_id: str) -> list[tuple[str, dict]]:
    ev: list[tuple[str, dict]] = [("run_started", {"run_id": run_id})]

    def tool(name: str, args: dict, preview: str) -> None:
        ev.append(("tool_call", {"name": name, "args": args}))
        ev.append(("tool_result", {"name": name, "preview": preview}))

    ev.append(("step_started", {"name": "plan"}))
    tool("web_search", {"query": SEARCHES[0], "max_results": 10}, NOT_KEPT)
    ev.append(("step_started", {"name": "discover"}))
    tool("seed_lookup", {"industry": "SaaS", "role": "VP Sales", "limit": 5}, NOT_KEPT)
    ev.append(("prospect_update", {**MAYA, "status": "discovered"}))
    ev.append(("step_started", {"name": "check_history", "prospect": "Maya Okafor"}))
    tool("get_activity_history", {"company": "Lumenstack", "name": "Maya Okafor"}, "0 prior events")
    for attempt in (SEARCHES[1:4], SEARCHES[4:7]):
        ev.append(("step_started", {"name": "research", "prospect": "Maya Okafor"}))
        for q in attempt:
            tool("web_search", {"query": q, "max_results": 10}, NOT_KEPT)
        ev.append(("step_started", {"name": "qualify", "prospect": "Maya Okafor"}))
    ev.append(("prospect_update", {"index": 0, "name": "Maya Okafor", "company": "Lumenstack",
                                   "status": "skipped_insufficient", "source_type": "seed", "score": 80}))
    return ev


def seed_demo(db: Session) -> str:
    """Create the sample campaign and return its id. Idempotent: an existing sample campaign is reused."""
    existing = db.scalars(select(models.Campaign).where(models.Campaign.name == CAMPAIGN_NAME)).first()
    if existing:
        return existing.id

    c = models.Campaign(
        name=CAMPAIGN_NAME,
        target_description="Heads of sales at growing B2B SaaS companies",
        criteria={"industries": ["SaaS"], "roles": ["VP Sales", "CRO"], "company_size": None, "geography": None},
        offering="AI-powered sales analytics", sender_name="Anushree")
    db.add(c)
    db.flush()
    run = models.Run(campaign_id=c.id, status="completed", steps_used=8, tokens_used=15306)
    db.add(run)
    db.flush()

    maya = models.Prospect(campaign_id=c.id, run_id=run.id, name="Maya Okafor", role="VP Sales",
                           company="Lumenstack", company_domain="lumenstack.io", source_type="seed",
                           status="skipped_insufficient")
    db.add(maya)
    db.flush()
    db.add_all([
        models.Evidence(prospect_id=maya.id, ref="e1", source_type="seed", url=None,
                        snippet="Maya Okafor — VP Sales at Lumenstack (SaaS)."),
        models.Evidence(prospect_id=maya.id, ref="e2", source_type="seed", url="https://lumenstack.io",
                        snippet="Lumenstack is a SaaS company (lumenstack.io)."),
        models.Qualification(
            prospect_id=maya.id, score=80, confidence="medium", evidence_ids=["e1", "e2"],
            insufficient_evidence=True,
            why_selected=("Maya Okafor holds the VP Sales title at Lumenstack, a SaaS company that provides "
                          "monitoring and observability solutions for software teams, matching the campaign's "
                          "focus on heads of sales in B2B SaaS."),
            why_now="No recent public signal was found that explains why to reach out now.",
            message_focus="None set: there is not enough reliable evidence to personalize a message."),
    ])
    events = _run_events(run.id)
    events.append(("prospect_update", {"index": 0, "prospect_id": maya.id, "name": "Maya Okafor",
                                       "status": "skipped_insufficient", "persisted": True}))
    events.append(("done", {"status": "completed", "tokens": 15306, "steps": 8}))
    for seq, (typ, data) in enumerate(events, start=1):
        db.add(models.RunEvent(run_id=run.id, seq=seq, type=typ, data=data))

    omar = models.Prospect(campaign_id=c.id, name="Omar Haddad", role="Head of Sales", company="Nimbus Ledger",
                           company_domain="nimbusledger.com", source_type="seed", status="drafted")
    db.add(omar)
    db.flush()
    db.add_all([
        models.Evidence(prospect_id=omar.id, ref="e1", source_type="seed", url="https://nimbusledger.com/news/1",
                        snippet="Announced SOC 2 Type II completion"),
        models.Evidence(prospect_id=omar.id, ref="e2", source_type="seed", url="https://nimbusledger.com/news/2",
                        snippet="Expanded to the DACH market with a new reseller"),
        models.Qualification(
            prospect_id=omar.id, score=78, confidence="medium", evidence_ids=["e1", "e2"],
            insufficient_evidence=False,
            why_selected="Omar Haddad leads sales at Nimbus Ledger, a SaaS company, matching the campaign's "
                         "focus on heads of sales at B2B SaaS.",
            why_now="Nimbus Ledger recently expanded into the DACH market through a new reseller.",
            message_focus="The DACH expansion and keeping pipeline visible across reseller and in-house reps."),
        models.Draft(prospect_id=omar.id, version=1, subject=OMAR_SUBJECT, body=OMAR_BODY,
                     cited_evidence_ids=["e1", "e2"], status="pending_review"),
    ])
    db.commit()
    return c.id
