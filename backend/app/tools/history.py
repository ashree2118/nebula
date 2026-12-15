import re

from sqlalchemy import select

from app.db import SessionLocal
from app.models import ActivityEvent

_SUFFIXES = {"inc", "llc", "ltd", "corp", "corporation", "co", "company", "gmbh", "plc"}


def _norm_company(s: str) -> str:
    words = re.findall(r"[a-z0-9]+", s.lower())
    while words and words[-1] in _SUFFIXES:
        words.pop()
    return " ".join(words)


def _norm_name(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", s.lower()))


def get_activity_history(company: str, name: str | None = None) -> list[dict]:
    """Prior outreach events for a company (and optionally a person), tolerant of
    casing, whitespace, punctuation and legal suffixes ("Acme, Inc." == "acme")."""
    want_company = _norm_company(company)
    want_name = _norm_name(name) if name else None
    with SessionLocal() as s:
        rows = s.scalars(select(ActivityEvent).order_by(ActivityEvent.created_at.desc())).all()
        return [
            {"kind": r.kind, "note": r.note, "created_at": r.created_at.isoformat()}
            for r in rows
            if _norm_company(r.company) == want_company
            and (want_name is None or _norm_name(r.name) == want_name)
        ]
