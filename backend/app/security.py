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
