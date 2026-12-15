import json
import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./nebula.db"
    app_password: str = "change-me"
    token_secret: str = "change-me-too"
    mcp_api_key: str = "change-me-mcp"
    mcp_url: str = ""
    groq_api_key: str = ""
    groq_model_strong: str = "llama-3.3-70b-versatile"
    groq_model_fast: str = "llama-3.1-8b-instant"
    tavily_api_key: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    cors_origins: str = "http://localhost:3000"
    daily_token_cap: int = 300000

    @property
    def cors_origin_list(self) -> list[str]:
        """Accepts a comma-separated list or a JSON list."""
        raw = self.cors_origins.strip()
        if raw.startswith("["):
            return [str(o).strip() for o in json.loads(raw) if str(o).strip()]
        return [o.strip() for o in raw.split(",") if o.strip()]

    def assert_safe_for_production(self) -> None:
        if self.database_url.startswith("sqlite"):
            return
        defaults = {"APP_PASSWORD": (self.app_password, "change-me"),
                    "TOKEN_SECRET": (self.token_secret, "change-me-too"),
                    "MCP_API_KEY": (self.mcp_api_key, "change-me-mcp")}
        bad = [k for k, (v, d) in defaults.items() if v == d]
        if bad:
            raise RuntimeError(f"Refusing to start with default secrets: set {', '.join(bad)}")

    @property
    def mcp_endpoint(self) -> str:
        """Where the agent reaches its own MCP server (loopback on the platform's PORT by default)."""
        return self.mcp_url or f"http://127.0.0.1:{os.getenv('PORT', '8000')}/mcp"


@lru_cache
def get_settings() -> Settings:
    return Settings()
