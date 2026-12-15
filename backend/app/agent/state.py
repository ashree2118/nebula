from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TypedDict

from pydantic import BaseModel

from app.config import get_settings
from app.llm import Usage
from app.schemas import Draft, EvidenceItem, ProspectCandidate, Qualification

MAX_TOOL_STEPS_PER_PROSPECT = 3
MAX_RUN_STEPS = 40
MAX_PROSPECTS_PER_RUN = 3
MAX_RESEARCH_RETRIES = 1


class ProspectWork(BaseModel):
    candidate: ProspectCandidate
    evidence: list[EvidenceItem] = []
    qualification: Qualification | None = None
    draft: Draft | None = None
    status: str = "discovered"
    research_attempts: int = 0
    error: str | None = None


class RunState(TypedDict, total=False):
    campaign: dict
    queries: list[str]
    prospects: list[ProspectWork]
    idx: int
    steps: int
    cancelled: bool
    instruction: str


Emit = Callable[[str, dict], Awaitable[None]]


@dataclass
class Deps:
    llm: object
    toolbox: object
    emit: Emit
    is_cancelled: Callable[[], bool] = lambda: False
    strong_model: str = field(default_factory=lambda: get_settings().groq_model_strong)
    fast_model: str = field(default_factory=lambda: get_settings().groq_model_fast)
    usage: Usage = field(default_factory=Usage)
    on_prospect_done: Callable[[int, "ProspectWork"], Awaitable[None]] | None = None
