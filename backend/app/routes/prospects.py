import asyncio

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.agent import nodes
from app.agent.state import Deps, ProspectWork
from app.db import get_db, get_session_factory
from app.llm import LLM, get_llm
from app.routes.runs import campaign_dict, client_ip, sse
from app.schemas import (
    ProspectCandidate, Qualification as QualS, EvidenceItem, RedraftIn, RunEventOut,
)
from app.security import check_rate_limit, check_token_cap, record_usage

router = APIRouter()


async def _redraft_events(prospect_id: str, instruction: str | None, llm: LLM, session_factory):
    events: list[RunEventOut] = []

    async def emit(t, d):
        events.append(RunEventOut(seq=len(events) + 1, type=t, data=d))

    with session_factory() as s:
        p = s.get(models.Prospect, prospect_id)
        camp = campaign_dict(s.get(models.Campaign, p.campaign_id))
        q = s.scalars(select(models.Qualification).where(
            models.Qualification.prospect_id == p.id)).first()
        ev = s.scalars(select(models.Evidence).where(models.Evidence.prospect_id == p.id)
                       .order_by(models.Evidence.ref)).all()
        work = ProspectWork(
            candidate=ProspectCandidate(name=p.name, role=p.role, company=p.company,
                                        company_domain=p.company_domain, source_type=p.source_type),
            evidence=[EvidenceItem(id=e.ref, source_type=e.source_type, url=e.url,
                                   snippet=e.snippet, retrieved_at=e.retrieved_at) for e in ev],
            qualification=QualS.model_validate(
                {c: getattr(q, c) for c in QualS.model_fields}) if q else None)
    deps = Deps(llm=llm, toolbox=None, emit=emit)
    await emit("run_started", {"prospect_id": prospect_id})
    status = "completed"
    if work.qualification is None or work.qualification.insufficient_evidence:
        await emit("error", {"message": "No qualified evidence to draft from.", "recoverable": False})
        status = "failed"
    else:
        try:
            await nodes.draft({"campaign": camp, "prospects": [work], "idx": 0,
                               "instruction": instruction}, deps)
        except Exception as e:  # noqa: BLE001
            work.status, work.error = "error", str(e)[:300]
        if work.status != "drafted":
            await emit("error", {"message": work.error or "Could not produce a valid draft.",
                                 "recoverable": True})
            status = "failed"
        else:
            with session_factory() as s:
                latest = s.scalars(select(models.Draft).where(models.Draft.prospect_id == prospect_id)
                                   .order_by(models.Draft.version.desc())).first()
                for d in s.scalars(select(models.Draft).where(
                        models.Draft.prospect_id == prospect_id,
                        models.Draft.status == "pending_review")):
                    d.status = "rejected"
                s.add(models.Draft(prospect_id=prospect_id, version=(latest.version if latest else 0) + 1,
                                   subject=work.draft.subject, body=work.draft.body,
                                   cited_evidence_ids=work.draft.cited_evidence_ids,
                                   status="pending_review"))
                s.get(models.Prospect, prospect_id).status = "drafted"
                s.commit()
    if deps.usage.total:  # count tokens even when the redraft failed
        with session_factory() as s:
            record_usage(s, None, deps.usage.total)
    await emit("done", {"status": status, "tokens": deps.usage.total})
    for e in events:
        yield e
        await asyncio.sleep(0)


@router.post("/prospects/{prospect_id}/redraft")
def redraft(prospect_id: str, body: RedraftIn, request: Request, db: Session = Depends(get_db),
            llm: LLM = Depends(get_llm), session_factory=Depends(get_session_factory)):
    if not db.get(models.Prospect, prospect_id):
        raise HTTPException(404, "Prospect not found")
    latest = db.scalars(select(models.Draft).where(models.Draft.prospect_id == prospect_id)
                        .order_by(models.Draft.version.desc())).first()
    if latest and latest.status in ("approved", "sent"):
        raise HTTPException(409, f"Latest draft is {latest.status}; a new draft would bypass that decision.")
    check_rate_limit(client_ip(request))
    check_token_cap(db)
    return sse(_redraft_events(prospect_id, body.instruction, llm, session_factory))
