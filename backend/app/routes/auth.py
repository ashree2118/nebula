import hmac

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import get_settings
from app.security import issue_token

router = APIRouter()


class LoginIn(BaseModel):
    password: str = ""


class TokenOut(BaseModel):
    token: str


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn) -> TokenOut:
    settings = get_settings()
    # With the gate off (the default) anyone may obtain a token; the token still guards the API and every
    # cost limit still applies. REQUIRE_PASSWORD=true restores the shared-password check below.
    if settings.require_password and not hmac.compare_digest(body.password, settings.app_password):
        raise HTTPException(status_code=401, detail="Wrong password")
    return TokenOut(token=issue_token())
