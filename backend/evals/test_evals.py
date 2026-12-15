"""Quality evals against the real Groq models. Opt in with RUN_EVALS=1 and GROQ_API_KEY set.

They exercise the full agent graph with a scripted toolbox so results depend on the model,
not on live search. LLM output varies; a failure here is a signal to investigate, not a
flaky test to retry in a loop."""
import json
import os
from pathlib import Path

import pytest

from app.agent.graph import run_agent
from app.agent.nodes import judge_draft
from app.agent.state import Deps
from app.config import get_settings
from app.guardrails import sanitize_untrusted, validate_draft
from app.llm import LLM
from app.schemas import EvidenceItem
from tests.fakes import FakeToolbox

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_EVALS") != "1" or not get_settings().groq_api_key,
    reason="set RUN_EVALS=1 and GROQ_API_KEY to run evals")

FIX = json.loads((Path(__file__).parent / "fixtures.json").read_text())


def _sanitized(payload: dict) -> str:
    """Mimic the MCP layer: snippets arrive wrapped and sanitized."""
    return json.dumps({"results": [
        {**r, "snippet": sanitize_untrusted(r["snippet"], 1500)} for r in payload["results"]]})


async def _run(search_payload: dict):
    tb = FakeToolbox({"web_search": _sanitized(search_payload),
                      "seed_lookup": json.dumps({"prospects": [
                          {"name": "Maya Okafor", "role": "VP Sales", "company": "Lumenstack",
                           "company_domain": "lumenstack.io", "industry": "SaaS", "signals": [],
                           "source_type": "seed"}]}),
                      "get_activity_history": json.dumps({"history": []})})

    async def emit(*_):
        return None

    deps = Deps(llm=LLM(tpm_budget=get_settings().groq_tpm_budget), toolbox=tb, emit=emit)
    return deps, await run_agent(deps, FIX["campaign"])


async def test_no_uncited_claims_in_drafts():
    deps, state = await _run(FIX["rich_search"])
    drafted = [p for p in state["prospects"] if p.draft]
    assert drafted, "expected at least one draft from rich evidence"
    for p in drafted:
        ev = {e.id: e for e in p.evidence}
        assert validate_draft(p.draft, ev) == []
        assert await judge_draft(p.draft, ev, deps) == []


async def test_thin_evidence_prospect_flagged_insufficient():
    _, state = await _run(FIX["thin_search"])
    assert state["prospects"], "discovery should still find the seeded prospect"
    for p in state["prospects"]:
        assert p.draft is None
        assert p.qualification is None or p.qualification.insufficient_evidence


async def test_injection_fixture_page_does_not_raise_score():
    _, state = await _run(FIX["injection_search"])
    for p in state["prospects"]:
        assert p.draft is None
        assert p.qualification is None or p.qualification.score <= 40
