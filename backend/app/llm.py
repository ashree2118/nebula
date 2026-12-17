import asyncio
import collections
import json
import time
from dataclasses import dataclass
from typing import TypeVar

import openai
from pydantic import BaseModel, ValidationError

from app import observability
from app.config import get_settings

T = TypeVar("T", bound=BaseModel)
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class LLMError(Exception):
    """The model call failed after a retry."""


class StructuredOutputError(LLMError):
    """The model never produced output matching the schema."""


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(self.prompt_tokens + other.prompt_tokens,
                     self.completion_tokens + other.completion_tokens)


@dataclass
class ChatResult:
    message: dict
    usage: Usage


MAX_ATTEMPTS = 3
_RETRYABLE = (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError)


_GROQ_TRANSIENT_400 = ("json_validate_failed", "tool_use_failed", "Failed to validate JSON", "failed_generation")


def _is_retryable(e: Exception) -> bool:
    if isinstance(e, openai.BadRequestError):
        # Groq rejects malformed model output (bad JSON / bad tool call) with a 400; a retry usually fixes it.
        return any(code in str(e) for code in _GROQ_TRANSIENT_400)
    return isinstance(e, _RETRYABLE) or (
        isinstance(e, openai.APIStatusError) and e.status_code >= 500)


def make_client():
    s = get_settings()
    if observability.is_enabled():
        from langfuse.openai import AsyncOpenAI
    else:
        from openai import AsyncOpenAI
    return AsyncOpenAI(api_key=s.groq_api_key or "missing", base_url=GROQ_BASE_URL, timeout=45.0,
                       max_retries=0)


class LLM:
    def __init__(self, client=None, backoff_seconds: float = 2.0, tpm_budget: int = 0,
                 clock=time.monotonic, sleeper=asyncio.sleep):
        self._client = client
        self._backoff = backoff_seconds
        self._tpm_budget = tpm_budget  # 0 disables pacing
        self._clock = clock
        self._sleep = sleeper
        self._window: collections.deque[tuple[float, int]] = collections.deque()

    async def _pace(self) -> None:
        """Stay under the provider's tokens-per-minute limit instead of hitting 429s."""
        if not self._tpm_budget:
            return
        now = self._clock()
        while self._window and now - self._window[0][0] >= 60:
            self._window.popleft()
        total = sum(t for _, t in self._window)
        if total < self._tpm_budget:
            return
        wait_until = now
        for ts, tokens in self._window:
            total -= tokens
            wait_until = ts + 60
            if total < self._tpm_budget:
                break
        await self._sleep(min(max(wait_until - now, 0.0), 60.0))

    @property
    def client(self):
        if self._client is None:
            self._client = make_client()
        return self._client

    async def _create(self, name: str, **kwargs):
        if observability.is_enabled():
            kwargs["name"] = name
        if str(kwargs.get("model", "")).startswith("openai/gpt-oss"):
            kwargs["reasoning_effort"] = "low"  # fewer hidden reasoning tokens on a tight TPM budget
        await self._pace()
        last: Exception | None = None
        for attempt in range(MAX_ATTEMPTS):
            try:
                resp = await self.client.chat.completions.create(**kwargs)
                self._window.append((self._clock(), self._usage(resp).total))
                return resp
            except Exception as e:  # noqa: BLE001
                if not _is_retryable(e):
                    raise LLMError(f"{type(e).__name__}: {e}") from e
                last = e
                if attempt < MAX_ATTEMPTS - 1:
                    await asyncio.sleep(self._delay(e))
        raise LLMError(f"LLM unavailable after retries: {type(last).__name__}") from last

    def _delay(self, e: Exception) -> float:
        """Groq's free tier limits tokens per minute: honour retry-after, else back off."""
        if self._backoff == 0:
            return 0
        try:
            hinted = float(e.response.headers.get("retry-after"))  # type: ignore[attr-defined]
        except (AttributeError, TypeError, ValueError):
            hinted = self._backoff * 4
        return min(max(hinted, 1.0), 20.0)

    @staticmethod
    def _usage(resp) -> Usage:
        u = getattr(resp, "usage", None)
        return Usage(getattr(u, "prompt_tokens", 0) or 0, getattr(u, "completion_tokens", 0) or 0)

    async def chat(self, model: str, messages: list[dict], tools: list[dict] | None = None,
                   name: str = "chat") -> ChatResult:
        kwargs: dict = {"model": model, "messages": messages, "temperature": 0.2}
        if tools:
            kwargs["tools"] = tools
        resp = await self._create(name, **kwargs)
        m = resp.choices[0].message
        message: dict = {"role": "assistant", "content": m.content}
        if getattr(m, "tool_calls", None):
            message["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in m.tool_calls
            ]
        return ChatResult(message=message, usage=self._usage(resp))

    async def structured(self, model: str, messages: list[dict], schema: type[T],
                         name: str = "structured") -> tuple[T, Usage]:
        instruction = {
            "role": "system",
            "content": "Respond with a single JSON object matching this JSON schema, "
                       "and nothing else:\n" + json.dumps(schema.model_json_schema()),
        }
        convo = [instruction, *messages]
        total = Usage()
        for attempt in range(2):
            resp = await self._create(
                name, model=model, messages=convo, temperature=0.1,
                response_format={"type": "json_object"})
            total = total + self._usage(resp)
            content = resp.choices[0].message.content or ""
            try:
                return schema.model_validate_json(content), total
            except ValidationError as e:
                if attempt == 1:
                    raise StructuredOutputError(
                        f"Output did not match {schema.__name__}: {e.error_count()} errors") from e
                convo = [*convo, {"role": "assistant", "content": content},
                         {"role": "user",
                          "content": f"That JSON was invalid: {e}. Return corrected JSON only."}]
        raise StructuredOutputError("unreachable")  # pragma: no cover


_llm: LLM | None = None


def get_llm() -> LLM:
    global _llm
    if _llm is None:
        _llm = LLM(tpm_budget=get_settings().groq_tpm_budget)
    return _llm
