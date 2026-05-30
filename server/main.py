import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from logging_config import setup_logging
from config import settings
from db import init_db, close_db
from routes import health, admin, auth_routes, dungeon, content, leaderboard

setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=== Dungeon Codex Server starting (debug=%s) ===", settings.debug)
    await init_db()
    logger.info("=== Server ready ===")
    yield
    logger.info("=== Server shutting down ===")
    await close_db()
    logger.info("=== Shutdown complete ===")


app = FastAPI(
    title="Dungeon Codex Server",
    version="0.1.0-test",
    debug=settings.debug,
    lifespan=lifespan,
)


# ── Request/response debug logging middleware ─────────────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.debug(
        "→ %s %s | client=%s",
        request.method,
        request.url.path,
        request.client.host if request.client else "unknown",
    )
    response = await call_next(request)
    logger.debug(
        "← %s %s | status=%s",
        request.method,
        request.url.path,
        response.status_code,
    )
    return response


# ── Global error handler ──────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "internal_server_error"})


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(health.router)
app.include_router(admin.router)
app.include_router(auth_routes.router)
app.include_router(dungeon.router)
app.include_router(content.router)
app.include_router(leaderboard.router)

logger.debug("All routers registered")
