import pytest
from fastapi import HTTPException

from app import security
from app.config import get_settings


@pytest.fixture(autouse=True)
def _reset():
    security.reset_rate_limits()
    yield
    security.reset_rate_limits()
    get_settings.cache_clear()


def test_rate_limit_blocks_sixth_run():
    for _ in range(5):
        security.check_rate_limit("1.2.3.4")
    with pytest.raises(HTTPException) as e:
        security.check_rate_limit("1.2.3.4")
    assert e.value.status_code == 429
    security.check_rate_limit("9.9.9.9")  # other clients unaffected


def test_token_cap_blocks_when_exceeded(session_factory, monkeypatch):
    monkeypatch.setenv("DAILY_TOKEN_CAP", "100")
    get_settings.cache_clear()
    with session_factory() as db:
        security.check_token_cap(db)  # under cap, fine
        security.record_usage(db, "run1", 60)
        security.check_token_cap(db)
        security.record_usage(db, "run1", 60)
        with pytest.raises(HTTPException) as e:
            security.check_token_cap(db)
        assert e.value.status_code == 429
