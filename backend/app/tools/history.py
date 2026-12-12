from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import ActivityEvent


def get_activity_history(company: str, name: str | None = None) -> list[dict]:
    with SessionLocal() as s:
        stmt = select(ActivityEvent).where(
            func.lower(ActivityEvent.company) == company.lower()
        )
        if name:
            stmt = stmt.where(func.lower(ActivityEvent.name) == name.lower())
        rows = s.scalars(stmt.order_by(ActivityEvent.created_at.desc())).all()
        return [
            {"kind": r.kind, "note": r.note, "created_at": r.created_at.isoformat()}
            for r in rows
        ]
