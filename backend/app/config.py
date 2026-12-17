import json
import os
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "sqlite:///./nebula.db"
    # The shared-password gate is OFF so reviewers can open the demo directly. Set REQUIRE_PASSWORD=true (and
    # APP_PASSWORD) to turn it back on. Rate limits and the daily token cap apply either way.
    require_password: bool = False
    app_password: str = "change-me"
    token_secret: str = "change-me-too"
    mcp_api_key: str = "change-me-mcp"
    mcp_url: str = ""
    groq_api_key: str = ""
    groq_model_strong: str = "openai/gpt-oss-120b"
    groq_model_fast: str = "openai/gpt-oss-20b"
    tavily_api_key: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    cors_origins: str = "http://localhost:3000"
    daily_token_cap: int = 300000
    groq_tpm_budget: int = 6500  # Groq free tier allows 8000 tokens/min per model; 0 disables pacing

    @property
    def sqlalchemy_url(self) -> str:
        """Providers hand out postgres:// or postgresql://; we use the psycopg 3 driver."""
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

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
        defaults = {"TOKEN_SECRET": (self.token_secret, "change-me-too"),
                    "MCP_API_KEY": (self.mcp_api_key, "change-me-mcp")}
        if self.require_password:  # the password only matters when the gate is on
            defaults = {"APP_PASSWORD": (self.app_password, "change-me"), **defaults}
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
