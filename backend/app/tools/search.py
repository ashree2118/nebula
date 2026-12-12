import httpx

from app.config import get_settings
from app.tools import seed
from app.tools.types import SearchResult

TAVILY_URL = "https://api.tavily.com/search"

__all__ = ["SearchResult", "web_search"]


async def web_search(query: str, max_results: int = 5) -> list[SearchResult]:
    """Live search via Tavily; falls back to the seed dataset. Never raises."""
    key = get_settings().tavily_api_key
    if key:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    TAVILY_URL,
                    json={"api_key": key, "query": query, "max_results": max_results},
                )
            if resp.status_code == 200:
                results = [
                    SearchResult(
                        title=r.get("title", ""), url=r.get("url", ""),
                        snippet=r.get("content", ""), source_type="live",
                    )
                    for r in resp.json().get("results", [])
                    if r.get("url")
                ]
                if results:
                    return results[:max_results]
        except (httpx.HTTPError, ValueError):
            pass
    return seed.seed_search(query, limit=max_results)
