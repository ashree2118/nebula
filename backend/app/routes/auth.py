import hmac

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import get_settings
from app.security import issue_token

router = APIRouter()


class LoginIn(BaseModel):
    password: str


class TokenOut(BaseModel):
    token: str


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn) -> TokenOut:
    if not hmac.compare_digest(body.password, get_settings().app_password):
        raise HTTPException(status_code=401, detail="Wrong password")
    return TokenOut(token=issue_token())
