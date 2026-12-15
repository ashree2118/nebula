import asyncio
import contextlib
from collections.abc import AsyncIterator, Callable

from app import models
from app.agent.graph import run_agent
from app.agent.state import Deps, ProspectWork
from app.schemas import RunEventOut
from app.security import record_usage

DepsFactory = Callable[..., Deps]  # (emit, is_cancelled, on_prospect_done) -> Deps


async def execute_run(run_id: str, campaign: dict, deps_factory: DepsFactory,
                      session_factory) -> AsyncIterator[RunEventOut]:
    """Run the agent graph in a task and yield its events as they happen.
    Closing or cancelling this generator (client stopped / disconnected) cancels the task."""
    queue: asyncio.Queue[RunEventOut | None] = asyncio.Queue()
    cancel = asyncio.Event()
    seq = 0
    finalized = False

    async def emit(type_: str, data: dict) -> None:
        nonlocal seq
        seq += 1
        ev = RunEventOut(seq=seq, type=type_, data=data)
        with session_factory() as s:
            s.add(models.RunEvent(run_id=run_id, seq=seq, type=type_, data=data))
            s.commit()
        queue.put_nowait(ev)

    async def on_done(index: int, p: ProspectWork) -> None:
        with session_factory() as s:
            run = s.get(models.Run, run_id)
            row = models.Prospect(
                campaign_id=run.campaign_id, run_id=run_id, name=p.candidate.name,
                role=p.candidate.role, company=p.candidate.company,
                company_domain=p.candidate.company_domain,
                source_type=p.candidate.source_type, status=p.status)
            s.add(row)
            s.flush()
            for e in p.evidence:
                s.add(models.Evidence(prospect_id=row.id, ref=e.id, source_type=e.source_type,
                                      url=e.url, snippet=e.snippet, retrieved_at=e.retrieved_at))
            if p.qualification:
                q = p.qualification
                s.add(models.Qualification(
                    prospect_id=row.id, score=q.score, confidence=q.confidence,
                    why_selected=q.why_selected, why_now=q.why_now, message_focus=q.message_focus,
                    evidence_ids=q.evidence_ids, insufficient_evidence=q.insufficient_evidence))
            if p.draft:
                s.add(models.Draft(prospect_id=row.id, version=1, subject=p.draft.subject,
                                   body=p.draft.body, cited_evidence_ids=p.draft.cited_evidence_ids,
                                   status="pending_review"))
            s.commit()
            prospect_id = row.id
        await emit("prospect_update", {"index": index, "prospect_id": prospect_id,
                                       "name": p.candidate.name, "status": p.status,
                                       "persisted": True})

    deps = deps_factory(emit, cancel.is_set, on_done)

    def finalize(status: str, steps: int = 0, error: str | None = None) -> None:
        nonlocal finalized
        if finalized:
            return
        finalized = True
        with session_factory() as s:
            run = s.get(models.Run, run_id)
            run.status, run.steps_used, run.tokens_used, run.error = (
                status, steps, deps.usage.total, error)
            s.commit()
            if deps.usage.total:
                record_usage(s, run_id, deps.usage.total)

    async def body() -> None:
        try:
            await _body()
        finally:
            queue.put_nowait(None)  # always unblock the consumer, even if emit/finalize raised

    async def _body() -> None:
        status, steps, error = "completed", 0, None
        try:
            await emit("run_started", {"run_id": run_id})
            state = await run_agent(deps, campaign)
            steps = state.get("steps", 0)
            if cancel.is_set() or state.get("cancelled"):
                status = "cancelled"
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            status, error = "failed", f"{type(e).__name__}: {e}"[:500]
            await emit("error", {"message": "The run failed unexpectedly.", "detail": error,
                                 "recoverable": False})
        finalize(status, steps, error)
        await emit("done", {"status": status, "tokens": deps.usage.total, "steps": steps})

    task = asyncio.create_task(body())
    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield item
    finally:
        if not task.done():
            cancel.set()
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
            finalize("cancelled")
