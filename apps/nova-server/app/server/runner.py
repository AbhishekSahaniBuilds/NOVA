import uvicorn

from app.core.config import settings
from app.core.logging_config import LOGGING_CONFIG


def start_server():
    debug_enabled = settings.debug and settings.app_env.strip().lower() in {
        "development",
        "local",
    }

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=debug_enabled,
        log_config=LOGGING_CONFIG,
    )
