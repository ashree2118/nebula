def test_login_wrong_password_401(client):
    assert client.post("/api/login", json={"password": "nope"}).status_code == 401


def test_login_returns_token_that_unlocks_api(client):
    token = client.post("/api/login", json={"password": "test-pass"}).json()["token"]
    r = client.get("/api/campaigns", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code != 401


def test_api_without_token_401(client):
    assert client.get("/api/campaigns").status_code == 401


def test_tampered_token_rejected(client):
    token = client.post("/api/login", json={"password": "test-pass"}).json()["token"]
    bad = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
    r = client.get("/api/campaigns", headers={"Authorization": f"Bearer {bad}"})
    assert r.status_code == 401


def test_open_demo_login_needs_no_password(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "require_password", False)
    r = client.post("/api/login", json={})
    assert r.status_code == 200
    token = r.json()["token"]
    assert client.get("/api/campaigns", headers={"Authorization": f"Bearer {token}"}).status_code != 401
    # the API itself is still not open: no token, no access
    assert client.get("/api/campaigns").status_code == 401


def test_password_gate_is_off_unless_enabled(monkeypatch):
    from app.config import Settings

    monkeypatch.delenv("REQUIRE_PASSWORD", raising=False)
    assert Settings(_env_file=None).require_password is False
