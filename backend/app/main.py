import hmac
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.config import get_settings
from app.db import init_db
from app.mcp_server import build_mcp
from app.observability import init_langfuse
from app.routes import activity, admin, auth, campaigns, drafts, prospects, runs
from app.security import require_auth


class McpGate:
    """ASGI wrapper: requires X-API-Key and forwards to the current MCP app."""

    def __init__(self) -> None:
        self.app = None

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return
        headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
        key = headers.get("x-api-key", "")
        if not hmac.compare_digest(key, get_settings().mcp_api_key):
            await JSONResponse({"detail": "Invalid API key"}, status_code=401)(scope, receive, send)
            return
        if self.app is None:
            await JSONResponse({"detail": "MCP not ready"}, status_code=503)(scope, receive, send)
            return
        await self.app(scope, receive, send)


mcp_gate = McpGate()


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings().assert_safe_for_production()
    init_db()
    init_langfuse()
    server = build_mcp()
    mcp_gate.app = server.streamable_http_app()
    async with server.session_manager.run():
        yield
    mcp_gate.app = None


app = FastAPI(title="Nebula", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

public = APIRouter(prefix="/api")
public.include_router(auth.router)


@public.get("/health")
def health() -> dict:
    return {"status": "ok"}


protected = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])
for r in (campaigns, runs, prospects, drafts, activity, admin):
    protected.include_router(r.router)


app.include_router(public)
app.include_router(protected)
app.router.routes.append(Route("/mcp", endpoint=mcp_gate, methods=["GET", "POST", "DELETE"]))
