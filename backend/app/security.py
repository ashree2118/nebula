import base64
import hashlib
import hmac
import time

from fastapi import Header, HTTPException

from app.config import get_settings

TOKEN_TTL_SECONDS = 24 * 3600


def _sign(payload: str) -> str:
    key = get_settings().token_secret.encode()
    return hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()


def issue_token() -> str:
    exp = str(int(time.time()) + TOKEN_TTL_SECONDS)
    payload = base64.urlsafe_b64encode(exp.encode()).decode()
    return f"{payload}.{_sign(payload)}"


def verify_token(token: str) -> bool:
    try:
        payload, sig = token.split(".", 1)
        if not hmac.compare_digest(sig, _sign(payload)):
            return False
        exp = int(base64.urlsafe_b64decode(payload.encode()).decode())
        return exp > time.time()
    except Exception:
        return False


def require_auth(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    if not verify_token(authorization[7:].strip()):
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# --- usage controls -------------------------------------------------------
import collections
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

RUNS_PER_HOUR = 5
_hits: dict[str, collections.deque] = collections.defaultdict(collections.deque)


def reset_rate_limits() -> None:
    _hits.clear()


def check_rate_limit(ip: str) -> None:
    """In-memory sliding window; fine for the single-instance demo deployment."""
    now = time.time()
    q = _hits[ip]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= RUNS_PER_HOUR:
        raise HTTPException(status_code=429, detail="Run limit reached (5 per hour). Try later.")
    q.append(now)


def check_token_cap(db: Session) -> None:
    from app.models import UsageLog

    today = datetime.now(timezone.utc).date()
    used = db.scalar(select(func.coalesce(func.sum(UsageLog.tokens), 0)).where(UsageLog.day == today))
    if used >= get_settings().daily_token_cap:
        raise HTTPException(status_code=429, detail="Daily token budget exhausted.")


def record_usage(db: Session, run_id: str | None, tokens: int) -> None:
    from app.models import UsageLog

    db.add(UsageLog(run_id=run_id, tokens=tokens))
    db.commit()
