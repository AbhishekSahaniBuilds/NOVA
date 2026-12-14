import logging

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Request

from app.core.config import settings
from app.core.logging_config import configure_logging

configure_logging()

from app.api import router
from app.core.lifespan import lifespan

logger = logging.getLogger(__name__)

debug_enabled = settings.debug and settings.app_env.strip().lower() in {
    "development",
    "local",
}


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="NOVA API",
    description=(
        "Neural Omni Vector Assistant backend API. "
        "Use bearer authentication for protected account, conversation, "
        "message, settings, and chat endpoints."
    ),
    version="1.0.0",
    debug=debug_enabled,
    lifespan=lifespan,
)


# ============================================================
# CORS MIDDLEWARE
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://192.168.0.108:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# API ROUTER
# ============================================================

app.include_router(
    router.api_router,
    prefix="/api",
)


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
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=debug_enabled,
        log_config=None,
    )
