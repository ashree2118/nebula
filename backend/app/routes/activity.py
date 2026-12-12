from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.db import get_db
from app.schemas import ActivityOut

router = APIRouter()


@router.get("/activity", response_model=list[ActivityOut])
def activity(db: Session = Depends(get_db)):
    return db.scalars(select(models.ActivityEvent)
                      .order_by(models.ActivityEvent.created_at.desc()).limit(200)).all()
