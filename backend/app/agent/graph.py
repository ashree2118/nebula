from langgraph.graph import END, START, StateGraph

from app.agent import nodes
from app.agent.state import Deps, RunState
from app.llm import LLMError

TERMINAL_BEFORE_ADVANCE = {"error"}


def _wrap(fn, per_prospect: bool):
    async def node(state: RunState, config):
        deps: Deps = config["configurable"]["deps"]
        if deps.is_cancelled():
            return {"cancelled": True}
        try:
            return await fn(state, deps)
        except LLMError as e:
            if not per_prospect:
                raise
            p = state["prospects"][state["idx"]]
            p.status, p.error = "error", str(e)[:300]
            await deps.emit("error", {"message": f"{p.candidate.name}: {e}", "recoverable": True})
            return {"prospects": state["prospects"]}

    return node


def _cur_status(state: RunState) -> str:
    return state["prospects"][state["idx"]].status


def _after_discover(state: RunState):
    if state.get("cancelled") or not state.get("prospects"):
        return END
    return "check_history"


def _after_history(state: RunState):
    if state.get("cancelled"):
        return END
    return "advance" if _cur_status(state) == "skipped_contacted" else "research"


def _after_research(state: RunState):
    if state.get("cancelled"):
        return END
    return "advance" if _cur_status(state) == "error" else "qualify"


def _after_qualify(state: RunState):
    if state.get("cancelled"):
        return END
    status = _cur_status(state)
    if status == "error":
        return "advance"
    return {"researching": "research", "qualified": "draft"}.get(status, "advance")


def _after_advance(state: RunState):
    if state.get("cancelled"):
        return END
    return "check_history" if state["idx"] < len(state["prospects"]) else END


def build_graph():
    g = StateGraph(RunState)
    g.add_node("plan", _wrap(nodes.plan, False))
    g.add_node("discover", _wrap(nodes.discover, False))
    g.add_node("check_history", _wrap(nodes.check_history, True))
    g.add_node("research", _wrap(nodes.research, True))
    g.add_node("qualify", _wrap(nodes.qualify, True))
    g.add_node("draft", _wrap(nodes.draft, True))
    g.add_node("advance", _wrap(nodes.advance, True))
    g.add_edge(START, "plan")
    g.add_edge("plan", "discover")
    g.add_conditional_edges("discover", _after_discover)
    g.add_conditional_edges("check_history", _after_history)
    g.add_conditional_edges("research", _after_research)
    g.add_conditional_edges("qualify", _after_qualify)
    g.add_edge("draft", "advance")
    g.add_conditional_edges("advance", _after_advance)
    return g.compile()


_graph = None


async def run_agent(deps: Deps, campaign: dict, steps: int = 0) -> RunState:
    global _graph
    if _graph is None:
        _graph = build_graph()
    return await _graph.ainvoke(
        {"campaign": campaign, "steps": steps, "idx": 0},
        config={"configurable": {"deps": deps}, "recursion_limit": 200},
    )
