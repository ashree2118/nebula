import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def _id() -> str:
    return uuid.uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


class _Row:
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Campaign(_Row, Base):
    __tablename__ = "campaigns"
    name: Mapped[str] = mapped_column(String(200))
    target_description: Mapped[str] = mapped_column(Text)
    criteria: Mapped[dict] = mapped_column(JSON)
    offering: Mapped[str] = mapped_column(Text)
    sender_name: Mapped[str] = mapped_column(String(200))


class Run(_Row, Base):
    __tablename__ = "runs"
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    steps_used: Mapped[int] = mapped_column(Integer, default=0)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class RunEvent(_Row, Base):
    __tablename__ = "run_events"
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"))
    seq: Mapped[int] = mapped_column(Integer)
    type: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSON, default=dict)


class Prospect(_Row, Base):
    __tablename__ = "prospects"
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"))
    run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str | None] = mapped_column(String(200), nullable=True)
    company: Mapped[str] = mapped_column(String(200))
    company_domain: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_type: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(30), default="discovered")


class Evidence(_Row, Base):
    __tablename__ = "evidence"
    prospect_id: Mapped[str] = mapped_column(ForeignKey("prospects.id"))
    ref: Mapped[str] = mapped_column(String(20))  # e1, e2 ... within the prospect
    source_type: Mapped[str] = mapped_column(String(10))
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    snippet: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Qualification(_Row, Base):
    __tablename__ = "qualifications"
    prospect_id: Mapped[str] = mapped_column(ForeignKey("prospects.id"))
    score: Mapped[int] = mapped_column(Integer)
    confidence: Mapped[str] = mapped_column(String(10))
    why_selected: Mapped[str] = mapped_column(Text)
    why_now: Mapped[str] = mapped_column(Text)
    message_focus: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    insufficient_evidence: Mapped[bool] = mapped_column(Boolean, default=False)


class Draft(_Row, Base):
    __tablename__ = "drafts"
    prospect_id: Mapped[str] = mapped_column(ForeignKey("prospects.id"))
    version: Mapped[int] = mapped_column(Integer, default=1)
    subject: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    cited_evidence_ids: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(20), default="pending_review")


class ActivityEvent(_Row, Base):
    __tablename__ = "activity_events"
    prospect_id: Mapped[str | None] = mapped_column(ForeignKey("prospects.id"), nullable=True)
    company: Mapped[str] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(30))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class UsageLog(_Row, Base):
    __tablename__ = "usage_logs"
    run_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tokens: Mapped[int] = mapped_column(Integer)
    day: Mapped[date] = mapped_column(default=lambda: _now().date())
