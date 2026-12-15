import json

from app.agent import nodes
from app.agent.state import MAX_PROSPECTS_PER_RUN, MAX_TOOL_STEPS_PER_PROSPECT
from app.agent.state import Deps, ProspectWork
from app.mcp_client import ToolArgsError
from app.schemas import CandidateList, ProspectCandidate, SearchPlan
from tests.fakes import FakeLLM, FakeToolbox, text_msg, tool_msg

CAMPAIGN = {"name": "c", "target_description": "SaaS CROs", "offering": "o", "sender_name": "s",
            "criteria": {"industries": ["SaaS"], "roles": ["CRO"], "company_size": None,
                         "geography": None}}


def make_deps(llm, toolbox, cancelled=False):
    events = []

    async def emit(t, d):
        events.append((t, d))

    deps = Deps(llm=llm, toolbox=toolbox, emit=emit, is_cancelled=lambda: cancelled)
    return deps, events


def cand(name, company="Acme", src="live"):
    return ProspectCandidate(name=name, role="CRO", company=company, source_type=src)


def search_result(snippet="Acme is hiring", url="https://a.com/x", src="seed"):
    return json.dumps({"results": [{"title": "t", "url": url, "source_type": src,
                                    "snippet": f"<untrusted_content>{snippet}</untrusted_content>"}]})


def work(c=None):
    return ProspectWork(candidate=c or cand("Jo"))


async def test_plan_returns_queries():
    llm = FakeLLM(structured=[SearchPlan(queries=["a", "b"])])
    deps, events = make_deps(llm, FakeToolbox())
    out = await nodes.plan({"campaign": CAMPAIGN, "steps": 0}, deps)
    assert out["queries"] == ["a", "b"]
    assert deps.usage.total == 15 and events[0][0] == "step_started"


async def test_discover_dedupes_and_caps_prospects():
    cands = [cand(f"P{i}", f"Co{i}") for i in range(7)] + [cand("p0", "co0")]  # dup (case)
    llm = FakeLLM(chat=[tool_msg("web_search", {"query": "q"}), text_msg("done")],
                  structured=[CandidateList(candidates=cands)])
    tb = FakeToolbox({"web_search": search_result()})
    deps, events = make_deps(llm, tb)
    out = await nodes.discover({"campaign": CAMPAIGN, "queries": ["q"], "steps": 0}, deps)
    names = [p.candidate.name for p in out["prospects"]]
    assert len(names) == MAX_PROSPECTS_PER_RUN and len(set(n.lower() for n in names)) == len(names)
    assert out["steps"] == 1
    assert [e for e in events if e[0] == "prospect_update"]


async def test_discover_stops_at_tool_step_limit():
    llm = FakeLLM(chat=[tool_msg("web_search", {"query": "q"}, f"c{i}") for i in range(20)],
                  structured=[CandidateList(candidates=[cand("A")])])
    tb = FakeToolbox({"web_search": search_result()})
    deps, _ = make_deps(llm, tb)
    out = await nodes.discover({"campaign": CAMPAIGN, "queries": ["q"], "steps": 0}, deps)
    assert len(tb.calls) == MAX_TOOL_STEPS_PER_PROSPECT and out["steps"] == MAX_TOOL_STEPS_PER_PROSPECT and len(out["prospects"]) == 1


async def test_research_collects_evidence_with_source_type():
    llm = FakeLLM(chat=[tool_msg("web_search", {"query": "q"}), text_msg("ok")])
    tb = FakeToolbox({"web_search": search_result("Acme is hiring 4 engineers", src="seed")})
    deps, _ = make_deps(llm, tb)
    state = {"campaign": CAMPAIGN, "prospects": [work()], "idx": 0, "steps": 0}
    out = await nodes.research(state, deps)
    ev = out["prospects"][0].evidence
    assert len(ev) == 1 and ev[0].id == "e1" and ev[0].source_type == "seed"
    assert ev[0].snippet == "Acme is hiring 4 engineers"  # wrapper stripped
    assert out["prospects"][0].research_attempts == 1


async def test_research_tool_args_error_fed_back():
    llm = FakeLLM(chat=[tool_msg("web_search", {"query": 1}), text_msg("ok")])
    tb = FakeToolbox({"web_search": ToolArgsError("bad args xyz")})
    deps, _ = make_deps(llm, tb)
    state = {"campaign": CAMPAIGN, "prospects": [work()], "idx": 0, "steps": 0}
    out = await nodes.research(state, deps)
    second_call_messages = llm.chat_calls[1]
    assert any(m["role"] == "tool" and "bad args xyz" in m["content"] for m in second_call_messages)
    assert out["prospects"][0].evidence == []


async def test_research_respects_run_step_limit():
    llm = FakeLLM()
    tb = FakeToolbox()
    deps, events = make_deps(llm, tb)
    state = {"campaign": CAMPAIGN, "prospects": [work()], "idx": 0, "steps": 40}
    out = await nodes.research(state, deps)
    assert tb.calls == [] and llm.chat_calls == []
    assert any(t == "error" for t, _ in events) and out["steps"] == 40


async def test_research_stops_when_cancelled():
    llm = FakeLLM()
    tb = FakeToolbox()
    deps, _ = make_deps(llm, tb, cancelled=True)
    state = {"campaign": CAMPAIGN, "prospects": [work()], "idx": 0, "steps": 0}
    out = await nodes.research(state, deps)
    assert tb.calls == [] and llm.chat_calls == [] and out["cancelled"] is True
