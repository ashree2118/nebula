import json

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app.guardrails import sanitize_untrusted
from app.tools import fetch, history, search, seed


def build_mcp() -> FastMCP:
    """Nebula research tools exposed over MCP. One instance per app startup."""
    mcp = FastMCP(
        "nebula-research",
        streamable_http_path="/mcp",
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    @mcp.tool()
    async def web_search(query: str, max_results: int = 5) -> str:
        """Search the web for companies, news, hiring and product signals. Falls back to a
        curated seed dataset when live search is unavailable. Each result has a source_type."""
        results = (await search.web_search(query, max(1, min(max_results, 4))))[:4]
        return json.dumps({"results": [
            {"title": sanitize_untrusted(r.title, max_chars=300), "url": r.url[:500],
             "source_type": r.source_type,
             "snippet": sanitize_untrusted(r.snippet, max_chars=450)}
            for r in results]})

    @mcp.tool()
    async def fetch_page(url: str) -> str:
        """Fetch and read a public https web page (company site, press release, news)."""
        r = await fetch.fetch_page(url)
        return json.dumps({"url": r.url, "truncated": r.truncated, "error": r.error,
                           "text": sanitize_untrusted(r.text) if r.text else ""})

    @mcp.tool()
    def seed_lookup(industry: str | None = None, role: str | None = None, limit: int = 10) -> str:
        """Look up prospects in the curated seed dataset by industry and/or role."""
        return json.dumps({"prospects": [p.model_dump() for p in
                                         seed.seed_lookup(industry, role, limit)]})

    @mcp.tool()
    def get_activity_history(company: str, name: str | None = None) -> str:
        """Check whether a company or person has already been contacted."""
        return json.dumps({"history": history.get_activity_history(company, name)})

    return mcp
