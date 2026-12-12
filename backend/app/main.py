from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import init_db
from app.routes import auth
from app.security import require_auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Nebula", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

public = APIRouter(prefix="/api")
public.include_router(auth.router)


@public.get("/health")
def health() -> dict:
    return {"status": "ok"}


protected = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])


@protected.get("/campaigns")
def list_campaigns() -> list:
    return []


app.include_router(public)
app.include_router(protected)
