from app.config import Settings


def test_mcp_endpoint_defaults_to_loopback_on_render_port(monkeypatch):
    monkeypatch.setenv("PORT", "10000")
    monkeypatch.delenv("MCP_URL", raising=False)
    assert Settings(_env_file=None).mcp_endpoint == "http://127.0.0.1:10000/mcp"


def test_mcp_endpoint_explicit_override(monkeypatch):
    monkeypatch.setenv("MCP_URL", "http://example.test/mcp")
    assert Settings(_env_file=None).mcp_endpoint == "http://example.test/mcp"
