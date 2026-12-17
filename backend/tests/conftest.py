import os

os.environ.setdefault("APP_PASSWORD", "test-pass")
os.environ.setdefault("REQUIRE_PASSWORD", "true")  # the gate is off by default; tests exercise it
os.environ.setdefault("TOKEN_SECRET", "test-secret")
os.environ.setdefault("MCP_API_KEY", "test-mcp")
os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import db
from app.main import app


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    db.Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture()
def client(session_factory):
    def _get_db():
        s = session_factory()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[db.get_db] = _get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client):
    token = client.post("/api/login", json={"password": "test-pass"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}
