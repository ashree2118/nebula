from typing import Literal

from pydantic import BaseModel


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str
    source_type: Literal["live", "seed"] = "live"
