import json
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager

import jsonschema
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from app.config import get_settings


class ToolArgsError(Exception):
    """Raised when the model asks for an unknown tool or passes invalid arguments."""


class Toolbox:
    """Thin MCP client. `session_factory()` returns an async context manager that
    yields an initialized ClientSession."""

    def __init__(self, session_factory: Callable[[], AbstractAsyncContextManager]):
        self._factory = session_factory
        self._schemas: dict[str, dict] | None = None
        self._openai: list[dict] | None = None

    async def _load(self) -> None:
        if self._openai is not None:
            return
        async with self._factory() as session:
            tools = (await session.list_tools()).tools
        self._schemas = {t.name: t.inputSchema for t in tools}
        self._openai = [
            {"type": "function", "function": {
                "name": t.name, "description": t.description or "", "parameters": t.inputSchema}}
            for t in tools
        ]

    async def list_openai_tools(self) -> list[dict]:
        await self._load()
        return self._openai or []

    async def call(self, name: str, args: dict) -> str:
        await self._load()
        schema = (self._schemas or {}).get(name)
        if schema is None:
            raise ToolArgsError(f"Unknown tool: {name}")
        try:
            jsonschema.validate(args, schema)
        except jsonschema.ValidationError as e:
            raise ToolArgsError(f"Invalid arguments for {name}: {e.message}") from e
        async with self._factory() as session:
            result = await session.call_tool(name, args)
        text = "\n".join(c.text for c in result.content if getattr(c, "text", None))
        if result.isError:
            return json.dumps({"error": text or "Tool failed"})
        return text


@asynccontextmanager
async def _http_session():
    s = get_settings()
    async with streamablehttp_client(s.mcp_endpoint, headers={"X-API-Key": s.mcp_api_key}) as (r, w, _):
        async with ClientSession(r, w) as session:
            await session.initialize()
            yield session


def http_toolbox() -> Toolbox:
    return Toolbox(_http_session)
