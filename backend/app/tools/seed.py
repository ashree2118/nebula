import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from app.tools.types import SearchResult

SEED_PATH = Path(__file__).resolve().parent.parent / "seed" / "seed_data.json"


class SeedProspect(BaseModel):
    name: str
    role: str
    company: str
    company_domain: str
    industry: str
    signals: list[str]
    source_type: Literal["seed"] = "seed"


@lru_cache
def _load() -> dict:
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


def _companies() -> dict[str, dict]:
    return {c["name"]: c for c in _load()["companies"]}


def seed_lookup(
    industry: str | None = None, role: str | None = None, limit: int = 10
) -> list[SeedProspect]:
    companies = _companies()
    out: list[SeedProspect] = []
    for p in _load()["prospects"]:
        c = companies[p["company"]]
        if industry and industry.lower() not in c["industry"].lower():
            continue
        if role and role.lower() not in p["role"].lower():
            continue
        out.append(
            SeedProspect(
                name=p["name"], role=p["role"], company=c["name"],
                company_domain=c["domain"], industry=c["industry"],
                signals=[s["text"] for s in c["signals"]],
            )
        )
    return out[:limit]


def seed_search(query: str, limit: int = 5) -> list[SearchResult]:
    tokens = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) > 2}
    scored: list[tuple[int, SearchResult]] = []
    for c in _load()["companies"]:
        for s in c["signals"]:
            hay = f"{c['name']} {c['industry']} {s['text']}".lower()
            score = sum(1 for t in tokens if t in hay)
            if score:
                scored.append(
                    (score, SearchResult(title=c["name"], url=s["url"],
                                         snippet=s["text"], source_type="seed"))
                )
    scored.sort(key=lambda x: -x[0])
    return [r for _, r in scored[:limit]]
