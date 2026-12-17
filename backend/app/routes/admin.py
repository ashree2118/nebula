from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import Base, get_db
from app.demo_data import seed_demo

router = APIRouter()
KEEP = {"usage_logs"}  # the daily cost cap must survive a demo reset


@router.post("/admin/reset")
def reset(db: Session = Depends(get_db)) -> dict:
    for table in reversed(Base.metadata.sorted_tables):
        if table.name not in KEEP:
            db.execute(table.delete())
    db.commit()
    return {"status": "reset"}


@router.post("/admin/seed-demo")
def load_demo(db: Session = Depends(get_db)) -> dict:
    return {"status": "seeded", "campaign_id": seed_demo(db)}
