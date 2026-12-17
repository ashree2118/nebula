from app.config import Settings


def test_mcp_endpoint_defaults_to_loopback_on_render_port(monkeypatch):
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.delenv("MCP_URL", raising=False)
    assert Settings(_env_file=None).mcp_endpoint == "http://127.0.0.1:10000/mcp"


def test_mcp_endpoint_explicit_override(monkeypatch):
    monkeypatch.setenv("MCP_URL", "http://example.test/mcp")
    assert Settings(_env_file=None).mcp_endpoint == "http://example.test/mcp"


import pytest


def test_cors_origins_accepts_comma_separated_and_json(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://a.vercel.app, https://b.com")
    assert Settings(_env_file=None).cors_origin_list == ["https://a.vercel.app", "https://b.com"]
    monkeypatch.setenv("CORS_ORIGINS", '["https://c.com"]')
    assert Settings(_env_file=None).cors_origin_list == ["https://c.com"]
    monkeypatch.setenv("CORS_ORIGINS", "")
    assert Settings(_env_file=None).cors_origin_list == []


def test_refuses_default_secrets_on_non_sqlite_database(monkeypatch):
    for k in ("APP_PASSWORD", "TOKEN_SECRET", "MCP_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None, database_url="postgresql+psycopg://u:p@h/db", require_password=True)
    with pytest.raises(RuntimeError, match="APP_PASSWORD"):
        s.assert_safe_for_production()
    Settings(_env_file=None, database_url="sqlite:///x.db").assert_safe_for_production()
    ok = Settings(_env_file=None, database_url="postgresql+psycopg://u:p@h/db",
                  app_password="a", token_secret="b", mcp_api_key="c")
    ok.assert_safe_for_production()


@pytest.mark.parametrize("raw", ["postgres://u:p@h/db", "postgresql://u:p@h/db", "postgresql+psycopg://u:p@h/db"])
def test_database_url_is_normalised_to_psycopg3(raw):
    assert Settings(_env_file=None, database_url=raw).sqlalchemy_url == "postgresql+psycopg://u:p@h/db"


def test_sqlite_url_untouched():
    assert Settings(_env_file=None, database_url="sqlite:///x.db").sqlalchemy_url == "sqlite:///x.db"


def test_open_demo_does_not_need_a_password_but_still_needs_signing_secrets(monkeypatch):
    for k in ("APP_PASSWORD", "TOKEN_SECRET", "MCP_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    s = Settings(_env_file=None, database_url="postgresql+psycopg://u:p@h/db", require_password=False)
    with pytest.raises(RuntimeError, match="TOKEN_SECRET") as e:
        s.assert_safe_for_production()
    assert "APP_PASSWORD" not in str(e.value)
