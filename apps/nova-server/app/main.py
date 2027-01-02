import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import router
from app.core.config import settings
from app.core.lifespan import lifespan
from app.core.logging_config import configure_logging
from app.server import endpoints, runner

configure_logging()

logger = logging.getLogger(__name__)

debug_enabled = settings.debug and settings.app_env.strip().lower() in {
    "development",
    "local",
}


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="NOVA Server",
    description="Backend for Neural Omni Vector Assistant",
    version="1.0.0",
    debug=debug_enabled,
    lifespan=lifespan,
)


# ============================================================
# CORS MIDDLEWARE
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# SERVER ENDPOINTS
# ============================================================

app.include_router(endpoints.router, tags=["Server"])


# ============================================================
# API ROUTER
# ============================================================

app.include_router(router.api_router, prefix="/api", tags=["API"])


# ============================================================
# EXCEPTION LOGGING
# ============================================================


@app.middleware("http")
async def log_unhandled_exception(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception:
        logger.exception("Unhandled application exception.")
        raise


# ============================================================
# SERVER STARTUP
# ============================================================

if __name__ == "__main__":
    runner.start_server()
