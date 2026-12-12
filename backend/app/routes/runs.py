from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.agent.runner import execute_run
from app.agent.state import Deps
from app.db import get_db, get_session_factory
from app.llm import LLM, get_llm
from app.mcp_client import Toolbox, http_toolbox
from app.schemas import RunEventOut, RunOut
from app.security import check_rate_limit, check_token_cap

router = APIRouter()
_toolbox: Toolbox | None = None


def get_toolbox() -> Toolbox:
    global _toolbox
    if _toolbox is None:
        _toolbox = http_toolbox()
    return _toolbox


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


def campaign_dict(c: models.Campaign) -> dict:
    return {"name": c.name, "target_description": c.target_description,
            "criteria": c.criteria, "offering": c.offering, "sender_name": c.sender_name}


def sse(events):
    async def gen():
        async for ev in events:
            yield f"data: {ev.model_dump_json()}\n\n"

    return StreamingResponse(
        gen(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/campaigns/{campaign_id}/run")
def start_run(campaign_id: str, request: Request, db: Session = Depends(get_db),
              llm: LLM = Depends(get_llm), toolbox: Toolbox = Depends(get_toolbox),
              session_factory=Depends(get_session_factory)):
    campaign = db.get(models.Campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found")
    check_rate_limit(client_ip(request))
    check_token_cap(db)
    run = models.Run(campaign_id=campaign_id, status="running")
    db.add(run)
    db.commit()

    def factory(emit, is_cancelled, on_done):
        return Deps(llm=llm, toolbox=toolbox, emit=emit, is_cancelled=is_cancelled,
                    on_prospect_done=on_done)

    return sse(execute_run(run.id, campaign_dict(campaign), factory, session_factory))


@router.get("/runs/{run_id}", response_model=RunOut)
def get_run(run_id: str, db: Session = Depends(get_db)) -> RunOut:
    run = db.get(models.Run, run_id)
    if not run:
        raise HTTPException(404, "Run not found")
    events = db.scalars(
        select(models.RunEvent).where(models.RunEvent.run_id == run_id)
        .order_by(models.RunEvent.seq)).all()
    return RunOut(
        id=run.id, campaign_id=run.campaign_id, status=run.status, steps_used=run.steps_used,
        tokens_used=run.tokens_used, error=run.error,
        events=[RunEventOut(seq=e.seq, type=e.type, data=e.data) for e in events])
