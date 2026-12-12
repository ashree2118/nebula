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
