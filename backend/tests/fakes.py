import json
from collections.abc import Callable

from app.llm import ChatResult, Usage
from app.mcp_client import ToolArgsError  # noqa: F401  (re-exported for tests)


def text_msg(content: str) -> dict:
    return {"role": "assistant", "content": content}


def tool_msg(name: str, args: dict, call_id: str = "c1") -> dict:
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": call_id, "type": "function",
         "function": {"name": name, "arguments": json.dumps(args)}}]}


class FakeLLM:
    """Scripted LLM. chat_script items: message dict or Exception.
    structured_script items: schema instance, Exception, or callable(messages)->instance."""

    def __init__(self, chat=(), structured=()):
        self.chat_script = list(chat)
        self.structured_script = list(structured)
        self.chat_calls: list[list[dict]] = []
        self.structured_calls: list[tuple[type, list[dict]]] = []

    async def chat(self, model, messages, tools=None, name="chat"):
        self.chat_calls.append([dict(m) for m in messages])
        item = self.chat_script.pop(0)
        if isinstance(item, Exception):
            raise item
        return ChatResult(message=item, usage=Usage(10, 5))

    async def structured(self, model, messages, schema, name="structured"):
        self.structured_calls.append((schema, [dict(m) for m in messages]))
        item = self.structured_script.pop(0)
        if isinstance(item, Exception):
            raise item
        if callable(item):
            item = item(messages)
        return item, Usage(10, 5)


TOOL_DEFS = [
    {"type": "function", "function": {"name": n, "description": n, "parameters": {"type": "object"}}}
    for n in ("web_search", "fetch_page", "seed_lookup", "get_activity_history")
]


class FakeToolbox:
    """results: name -> str | Exception | callable(args)->str. Records calls."""

    def __init__(self, results: dict | None = None):
        self.results = results or {}
        self.calls: list[tuple[str, dict]] = []

    async def list_openai_tools(self):
        return TOOL_DEFS

    async def call(self, name, args):
        self.calls.append((name, args))
        r = self.results.get(name, "{}")
        if isinstance(r, list):
            r = r.pop(0) if len(r) > 1 else r[0]
        if isinstance(r, Exception):
            raise r
        return r(args) if callable(r) else r
