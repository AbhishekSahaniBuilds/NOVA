import logging
import logging.config
import os

from app.core.config import settings


def get_logging_config() -> dict:
    os.environ.pop("GROQ_LOG", None)

    is_development = settings.app_env.strip().lower() in {"development", "local"}
    app_level = "DEBUG" if (is_development and settings.debug) else "INFO"

    third_party_loggers = {
        name: {"level": "WARNING", "propagate": True}
        for name in (
            "watchfiles",
            "watchfiles.main",
            "groq",
            "google",
            "google_genai",
            "google.genai",
            "httpx",
            "httpx2",
            "httpcore",
            "httpcore2",
            "h11",
            "h11s",
            "anyio",
            "urllib3",
            "requests",
            "aiohttp",
            "pymongo",
        )
    }

    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "console_fmt": {
                "()": "uvicorn.logging.DefaultFormatter",
                "fmt": "%(levelprefix)s %(asctime)s | %(name)s | %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
                "use_colors": True,
            },
            "file_fmt": {
                "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "console_fmt",
                "stream": "ext://sys.stderr",
            },
            "file": {
                "class": "logging.FileHandler",
                "formatter": "file_fmt",
                "filename": "app.log",
                "encoding": "utf8",
            },
        },
        "root": {
            "handlers": ["console", "file"],
            "level": "INFO",
        },
        "loggers": {
            "app": {
                "handlers": ["console", "file"],
                "level": app_level,
                "propagate": False,
            },
            "uvicorn": {
                "handlers": ["console", "file"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn.error": {
                "handlers": ["console", "file"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn.access": {
                "handlers": ["console", "file"],
                "level": "WARNING",
                "propagate": False,
            },
            **third_party_loggers,
        },
    }


LOGGING_CONFIG = get_logging_config()


def configure_logging() -> None:
    logging.config.dictConfig(LOGGING_CONFIG)
