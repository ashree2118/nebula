from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SourceType = Literal["live", "seed"]
EventType = Literal[
    "run_started", "step_started", "tool_call", "tool_result",
    "prospect_update", "token", "error", "done",
]


class Criteria(BaseModel):
    industries: list[str] = []
    company_size: str | None = None
    roles: list[str] = []
    geography: str | None = None


class CampaignIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    target_description: str = Field(min_length=1)
    criteria: Criteria = Criteria()
    offering: str = Field(min_length=1)
    sender_name: str = Field(min_length=1, max_length=200)


class SearchPlan(BaseModel):
    queries: list[str] = Field(min_length=1, max_length=4)


class ProspectCandidate(BaseModel):
    name: str
    role: str | None = None
    company: str
    company_domain: str | None = None
    source_type: SourceType


class CandidateList(BaseModel):
    candidates: list[ProspectCandidate]


class EvidenceItem(BaseModel):
    id: str
    source_type: SourceType
    url: str | None = None
    snippet: str
    retrieved_at: datetime


class Qualification(BaseModel):
    score: int = Field(ge=0, le=100)
    confidence: Literal["low", "medium", "high"]
    why_selected: str
    why_now: str
    message_focus: str
    evidence_ids: list[str]
    insufficient_evidence: bool


class Draft(BaseModel):
    subject: str
    body: str
    cited_evidence_ids: list[str]


class RunEventOut(BaseModel):
    seq: int
    type: EventType
    data: dict


class JudgeVerdict(BaseModel):
    unsupported_claims: list[str] = []


class RunOut(BaseModel):
    id: str
    campaign_id: str
    status: str
    steps_used: int
    tokens_used: int
    error: str | None = None
    events: list[RunEventOut] = []
