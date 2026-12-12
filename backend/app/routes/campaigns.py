from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import get_db
from app.schemas import (
    CampaignIn, CampaignOut, DraftOut, EvidenceOut, ProspectDetail, ProspectOut, QualificationOut,
)

router = APIRouter()


def prospect_detail(db: Session, p: models.Prospect) -> ProspectDetail:
    q = db.scalars(select(models.Qualification).where(models.Qualification.prospect_id == p.id)).first()
    ev = db.scalars(select(models.Evidence).where(models.Evidence.prospect_id == p.id)
                    .order_by(models.Evidence.ref)).all()
    d = db.scalars(select(models.Draft).where(models.Draft.prospect_id == p.id)
                   .order_by(models.Draft.version.desc())).first()
    return ProspectDetail(
        **ProspectOut.model_validate(p).model_dump(),
        qualification=QualificationOut.model_validate(q) if q else None,
        evidence=[EvidenceOut.model_validate(e) for e in ev],
        latest_draft=DraftOut.model_validate(d) if d else None)


@router.post("/campaigns", response_model=CampaignOut)
def create_campaign(body: CampaignIn, db: Session = Depends(get_db)):
    c = models.Campaign(name=body.name, target_description=body.target_description,
                        criteria=body.criteria.model_dump(), offering=body.offering,
                        sender_name=body.sender_name)
    db.add(c)
    db.commit()
    return c


@router.get("/campaigns", response_model=list[CampaignOut])
def list_campaigns(db: Session = Depends(get_db)):
    return db.scalars(select(models.Campaign).order_by(models.Campaign.created_at.desc())).all()


@router.get("/campaigns/{campaign_id}", response_model=CampaignOut)
def get_campaign(campaign_id: str, db: Session = Depends(get_db)):
    c = db.get(models.Campaign, campaign_id)
    if not c:
        raise HTTPException(404, "Campaign not found")
    return c


@router.get("/campaigns/{campaign_id}/prospects", response_model=list[ProspectDetail])
def list_prospects(campaign_id: str, db: Session = Depends(get_db)):
    rows = db.scalars(select(models.Prospect).where(models.Prospect.campaign_id == campaign_id)
                      .order_by(models.Prospect.created_at)).all()
    return [prospect_detail(db, p) for p in rows]


@router.get("/prospects/{prospect_id}", response_model=ProspectDetail)
def get_prospect(prospect_id: str, db: Session = Depends(get_db)):
    p = db.get(models.Prospect, prospect_id)
    if not p:
        raise HTTPException(404, "Prospect not found")
    return prospect_detail(db, p)
