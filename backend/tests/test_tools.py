import httpx
import pytest
import respx

from app.config import get_settings
from app.models import ActivityEvent
from app.tools import fetch, history, search, seed


@pytest.fixture(autouse=True)
def tavily_key(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


TAVILY = "https://api.tavily.com/search"


@respx.mock
async def test_web_search_live():
    respx.post(TAVILY).mock(return_value=httpx.Response(200, json={"results": [
        {"title": "T", "url": "https://a.com", "content": "snippet"}]}))
    res = await search.web_search("acme hiring")
    assert len(res) == 1 and res[0].source_type == "live" and res[0].url == "https://a.com"


@respx.mock
async def test_web_search_falls_back_on_429():
    respx.post(TAVILY).mock(return_value=httpx.Response(429))
    res = await search.web_search("saas hiring")
    assert res and all(r.source_type == "seed" for r in res)


@respx.mock
async def test_web_search_falls_back_on_empty():
    respx.post(TAVILY).mock(return_value=httpx.Response(200, json={"results": []}))
    res = await search.web_search("saas hiring")
    assert res and all(r.source_type == "seed" for r in res)


@pytest.fixture()
def public_dns(monkeypatch):
    monkeypatch.setattr(fetch, "_resolve", lambda host: ["93.184.216.34"])


async def test_fetch_rejects_http():
    r = await fetch.fetch_page("http://example.com/")
    assert r.error and not r.text


async def test_fetch_rejects_linkedin(public_dns):
    r = await fetch.fetch_page("https://www.linkedin.com/in/someone")
    assert r.error


@respx.mock
async def test_fetch_rejects_private_ip():
    route = respx.get("https://127.0.0.1/").mock(return_value=httpx.Response(200, text="x"))
    r = await fetch.fetch_page("https://127.0.0.1/")
    assert r.error and not route.called


@respx.mock
async def test_fetch_truncates_large_body(public_dns):
    respx.get("https://example.com/big").mock(
        return_value=httpx.Response(200, text="<p>" + "a" * 300_000 + "</p>"))
    r = await fetch.fetch_page("https://example.com/big")
    assert r.truncated is True and r.error is None and len(r.text) <= 8000


@respx.mock
async def test_fetch_strips_html(public_dns):
    respx.get("https://example.com/p").mock(return_value=httpx.Response(
        200, text="<html><script>x()</script><body><h1>Hi</h1><p>there</p></body></html>"))
    r = await fetch.fetch_page("https://example.com/p")
    assert "Hi" in r.text and "there" in r.text and "<h1>" not in r.text and "x()" not in r.text


def test_seed_lookup_filters_by_industry():
    res = seed.seed_lookup(industry="healthcare", limit=50)
    assert res and all(p.industry.lower() == "healthcare" for p in res)
    assert all(p.source_type == "seed" and p.signals for p in res)


def test_seed_dataset_size():
    assert len(seed.seed_lookup(limit=1000)) == 36


def test_history_returns_prior_contact(session_factory, monkeypatch):
    monkeypatch.setattr(history, "SessionLocal", session_factory)
    with session_factory() as s:
        s.add(ActivityEvent(company="Acme", name="Jo", kind="sent", note="n"))
        s.commit()
    rows = history.get_activity_history("acme")
    assert len(rows) == 1 and rows[0]["kind"] == "sent"
    assert history.get_activity_history("other") == []


def test_history_matches_company_name_variants(session_factory, monkeypatch):
    monkeypatch.setattr(history, "SessionLocal", session_factory)
    with session_factory() as s:
        s.add(ActivityEvent(company="Acme, Inc.", name="Jo Smith", kind="sent", note="n"))
        s.commit()
    assert len(history.get_activity_history("  ACME ", "jo  smith")) == 1
    assert history.get_activity_history("Acme Industries") == []


def test_fetch_strips_nul_bytes():
    from app.tools.fetch import _Text
    p = _Text()
    p.feed("<p>a\x00b</p>")
    assert all("\x00" not in x for x in p.parts)
