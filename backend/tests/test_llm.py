from types import SimpleNamespace

import httpx
import openai
import pytest
from pydantic import BaseModel

from app.llm import LLM, LLMError, StructuredOutputError


class Out(BaseModel):
    a: int


def _resp(content="{}", tool_calls=None, pt=10, ct=5):
    msg = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(
        choices=[SimpleNamespace(message=msg)],
        usage=SimpleNamespace(prompt_tokens=pt, completion_tokens=ct),
    )


def _rate_limit():
    req = httpx.Request("POST", "http://x")
    return openai.RateLimitError("slow down", response=httpx.Response(429, request=req), body=None)


class FakeClient:
    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _llm(script):
    c = FakeClient(script)
    return LLM(client=c, backoff_seconds=0), c


async def test_structured_valid_json():
    llm, _ = _llm([_resp('{"a": 3}')])
    out, usage = await llm.structured("m", [{"role": "user", "content": "x"}], Out)
    assert out.a == 3 and usage.prompt_tokens == 10 and usage.completion_tokens == 5


async def test_structured_retries_on_invalid_then_succeeds():
    llm, c = _llm([_resp('{"a": "nope"}'), _resp('{"a": 7}')])
    out, usage = await llm.structured("m", [{"role": "user", "content": "x"}], Out)
    assert out.a == 7 and len(c.calls) == 2
    assert usage.prompt_tokens == 20  # usage summed across attempts


async def test_structured_raises_after_second_invalid():
    llm, _ = _llm([_resp("not json"), _resp("still not")])
    with pytest.raises(StructuredOutputError):
        await llm.structured("m", [{"role": "user", "content": "x"}], Out)


async def test_chat_retries_once_on_429():
    llm, c = _llm([_rate_limit(), _resp("hi")])
    res = await llm.chat("m", [{"role": "user", "content": "x"}])
    assert res.message["content"] == "hi" and len(c.calls) == 2 and res.usage.prompt_tokens == 10


async def test_chat_raises_llmerror_after_three_429():
    llm, c = _llm([_rate_limit(), _rate_limit(), _rate_limit()])
    with pytest.raises(LLMError):
        await llm.chat("m", [{"role": "user", "content": "x"}])
    assert len(c.calls) == 3


async def test_chat_succeeds_on_third_attempt_after_two_429():
    llm, c = _llm([_rate_limit(), _rate_limit(), _resp("ok")])
    res = await llm.chat("m", [{"role": "user", "content": "x"}])
    assert res.message["content"] == "ok" and len(c.calls) == 3


async def test_chat_returns_tool_calls_as_dicts():
    tc = SimpleNamespace(id="c1", type="function",
                         function=SimpleNamespace(name="web_search", arguments='{"query":"q"}'))
    llm, _ = _llm([_resp(None, tool_calls=[tc])])
    res = await llm.chat("m", [{"role": "user", "content": "x"}], tools=[{"type": "function"}])
    assert res.message["tool_calls"][0] == {
        "id": "c1", "type": "function",
        "function": {"name": "web_search", "arguments": '{"query":"q"}'}}


def _bad_request(msg):
    req = httpx.Request("POST", "http://x")
    return openai.BadRequestError(msg, response=httpx.Response(400, request=req), body=None)


async def test_groq_json_validate_failed_is_retried_once():
    llm, c = _llm([_bad_request("json_validate_failed: Failed to generate JSON"), _resp('{"a": 1}')])
    out, _ = await llm.structured("m", [{"role": "user", "content": "x"}], Out)
    assert out.a == 1 and len(c.calls) == 2


async def test_groq_tool_use_failed_is_retried_once():
    llm, c = _llm([_bad_request("tool_use_failed: bad tool call"), _resp("ok")])
    res = await llm.chat("m", [{"role": "user", "content": "x"}])
    assert res.message["content"] == "ok" and len(c.calls) == 2


async def test_other_bad_request_is_not_retried():
    llm, c = _llm([_bad_request("model_not_found")])
    with pytest.raises(LLMError):
        await llm.chat("m", [{"role": "user", "content": "x"}])
    assert len(c.calls) == 1


async def test_pacer_waits_when_token_budget_for_the_minute_is_spent():
    sleeps = []
    now = [1000.0]

    async def fake_sleep(s):
        sleeps.append(s)
        now[0] += s

    c = FakeClient([_resp("{}", pt=10, ct=5), _resp("{}", pt=1, ct=1)])
    llm = LLM(client=c, backoff_seconds=0, tpm_budget=10, clock=lambda: now[0], sleeper=fake_sleep)
    await llm.chat("m", [{"role": "user", "content": "x"}])
    assert sleeps == []  # nothing spent yet
    now[0] += 5
    await llm.chat("m", [{"role": "user", "content": "x"}])
    assert len(sleeps) == 1 and 50 <= sleeps[0] <= 60  # waits for the 15 spent tokens to age out


async def test_pacer_disabled_by_default():
    sleeps = []

    async def fake_sleep(s):
        sleeps.append(s)

    c = FakeClient([_resp("{}"), _resp("{}")])
    llm = LLM(client=c, backoff_seconds=0, sleeper=fake_sleep)
    await llm.chat("m", [{"role": "user", "content": "x"}])
    await llm.chat("m", [{"role": "user", "content": "x"}])
    assert sleeps == []


async def test_gpt_oss_requests_use_low_reasoning_effort():
    llm, c = _llm([_resp("ok"), _resp("ok")])
    await llm.chat("openai/gpt-oss-120b", [{"role": "user", "content": "x"}])
    await llm.chat("some/other-model", [{"role": "user", "content": "x"}])
    assert c.calls[0]["reasoning_effort"] == "low" and "reasoning_effort" not in c.calls[1]


async def test_groq_failed_to_validate_json_wording_is_retried():
    # The 400 Groq actually returned in a live run did not contain the literal code "json_validate_failed".
    msg = "Error code: 400 - Failed to validate JSON. Please adjust your prompt. See 'failed_generation' for more details."
    llm, c = _llm([_bad_request(msg), _resp('{"a": 1}')])
    out, _ = await llm.structured("m", [{"role": "user", "content": "x"}], Out)
    assert out.a == 1 and len(c.calls) == 2
