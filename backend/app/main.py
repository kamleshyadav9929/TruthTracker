"""
app/main.py
────────────
FastAPI application entry point.

Responsibilities
────────────────
  • Create the FastAPI application instance
  • Register CORS middleware (permissive for development)
  • Manage the MongoDB connection pool via the lifespan context manager
  • Mount versioned API routers
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import connect_db, close_db
from app.api.endpoints import router as api_router

settings = get_settings()


# ── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    ASGI lifespan context manager.
    Code before 'yield' runs at startup; code after runs at shutdown.
    This replaces the deprecated @app.on_event("startup/shutdown") pattern.
    """
    # ── Startup ──────────────────────────────────────────────────────────
    await connect_db()
    yield
    # ── Shutdown ─────────────────────────────────────────────────────────
    await close_db()


# ── Application Factory ───────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "TruthTracker (Kaam) — Automated self-accountability engine. "
        "Ingests Android telemetry and runs a 100-rule verification matrix "
        "to detect contradictions between declared tasks and actual behaviour."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# ── Middleware ────────────────────────────────────────────────────────────────

# Allow all origins in development.
# Replace allow_origins=["*"] with a specific allowlist before going to production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(api_router, prefix="/api/v1")


# ── Direct Execution (dev only) ───────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
