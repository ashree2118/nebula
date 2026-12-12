from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import get_db
from app.schemas import ApprovalItem, DraftEdit, DraftOut, ProspectOut

router = APIRouter()


def _draft(db: Session, draft_id: str) -> models.Draft:
    d = db.get(models.Draft, draft_id)
    if not d:
        raise HTTPException(404, "Draft not found")
    return d


def _transition(db: Session, d: models.Draft, allowed_from: str, to: str, kind: str) -> models.Draft:
    if d.status != allowed_from:
        raise HTTPException(409, f"Draft is {d.status}; expected {allowed_from}.")
    p = db.get(models.Prospect, d.prospect_id)
    d.status = to
    db.add(models.ActivityEvent(prospect_id=p.id, company=p.company, name=p.name, kind=kind,
                                note=f"Draft v{d.version}"))
    db.commit()
    return d


@router.patch("/drafts/{draft_id}", response_model=DraftOut)
def edit_draft(draft_id: str, body: DraftEdit, db: Session = Depends(get_db)):
    d = _draft(db, draft_id)
    if d.status != "pending_review":
        raise HTTPException(409, f"Draft is {d.status}; only pending drafts can be edited.")
    d.subject, d.body = body.subject, body.body
    db.commit()
    return d


@router.post("/drafts/{draft_id}/approve", response_model=DraftOut)
def approve(draft_id: str, db: Session = Depends(get_db)):
    return _transition(db, _draft(db, draft_id), "pending_review", "approved", "approved")


@router.post("/drafts/{draft_id}/reject", response_model=DraftOut)
def reject(draft_id: str, db: Session = Depends(get_db)):
    return _transition(db, _draft(db, draft_id), "pending_review", "rejected", "rejected")


@router.post("/drafts/{draft_id}/mark-sent", response_model=DraftOut)
def mark_sent(draft_id: str, db: Session = Depends(get_db)):
    return _transition(db, _draft(db, draft_id), "approved", "sent", "sent")


@router.get("/approvals", response_model=list[ApprovalItem])
def approvals(db: Session = Depends(get_db)):
    drafts = db.scalars(select(models.Draft).where(models.Draft.status == "pending_review")
                        .order_by(models.Draft.created_at.desc())).all()
    out = []
    for d in drafts:
        p = db.get(models.Prospect, d.prospect_id)
        q = db.scalars(select(models.Qualification)
                       .where(models.Qualification.prospect_id == p.id)).first()
        out.append(ApprovalItem(draft=DraftOut.model_validate(d), prospect=ProspectOut.model_validate(p),
                                score=q.score if q else None, confidence=q.confidence if q else None))
    return out
