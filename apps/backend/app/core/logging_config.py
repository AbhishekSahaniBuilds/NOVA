import logging
import os

from app.core.config import settings


def configure_logging() -> None:
    os.environ.pop("GROQ_LOG", None)

    is_development = settings.app_env.strip().lower() in {
        "development",
        "local",
    }
    root_level = logging.DEBUG if is_development and settings.debug else logging.INFO

    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=root_level,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    else:
        root_logger.setLevel(root_level)

    logging.getLogger("app").setLevel(
        logging.DEBUG if is_development and settings.debug else logging.INFO
    )
    third_party_levels = (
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
        "pymongo.topology",
    )
    for logger_name in third_party_levels:
        third_party_logger = logging.getLogger(logger_name)
        third_party_logger.setLevel(logging.WARNING)

    for logger_name in tuple(logging.Logger.manager.loggerDict):
        if (
            logger_name == "httpx"
            or logger_name.startswith("httpx.")
            or logger_name == "httpx2"
            or logger_name.startswith("httpx2.")
            or logger_name == "httpcore"
            or logger_name.startswith("httpcore.")
            or logger_name == "httpcore2"
            or logger_name.startswith("httpcore2.")
        ):
            logging.getLogger(logger_name).setLevel(logging.WARNING)

    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
