import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.database import connect_to_mongodb, disconnect_from_mongodb
from app.core.logging_config import configure_logging
from app.database.setup import setup_database
from app.integrations.ai.providers.google import (
    connect_to_gemini,
    disconnect_to_gemini,
)
from app.integrations.ai.providers.groq import (
    connect_to_groq,
    disconnect_to_groq,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("================Starting Server================")
    logger.info("NOVA Server startup initiated.")

    app.state.groq_client = None
    app.state.gemini_client = None
    app.state.mongodb_client = None
    app.state.mongodb_database = None

    try:
        mongodb_ready = False
        groq_ready = False

        try:
            mongodb_result = await connect_to_mongodb()
            if mongodb_result.get("success"):
                app.state.mongodb_client = mongodb_result["client"]
                app.state.mongodb_database = mongodb_result["database"]
                await setup_database(app.state.mongodb_database)
                mongodb_ready = True
                logger.info("MongoDB connection established.")
            else:
                logger.error(
                    "MongoDB connection failed: %s",
                    mongodb_result.get("error"),
                )
        except Exception:
            logger.exception("Database initialization failed.")
            if app.state.mongodb_client is not None:
                await disconnect_from_mongodb(app.state.mongodb_client)
                app.state.mongodb_client = None
                app.state.mongodb_database = None

        try:
            groq_result = await connect_to_groq()
            if groq_result.get("success"):
                app.state.groq_client = groq_result.get("client")
                groq_ready = True
                logger.info("Groq client initialized.")
            else:
                logger.error(
                    "Groq client initialization failed: %s",
                    groq_result.get("error"),
                )
        except Exception:
            logger.exception("Groq client initialization failed.")

        if settings.gemini_api_key:
            try:
                gemini_result = await connect_to_gemini()
                if gemini_result.get("success"):
                    app.state.gemini_client = gemini_result.get("client")
                    logger.info("Gemini client initialized.")
                else:
                    logger.error(
                        "Gemini client initialization failed: %s",
                        gemini_result.get("error"),
                    )
            except Exception:
                logger.exception("Gemini client initialization failed.")

        if mongodb_ready and groq_ready:
            logger.info("NOVA Server startup completed.")
        else:
            logger.error(
                "NOVA Server startup completed with required dependencies unavailable."
            )

        yield

    finally:
        logger.info("NOVA Server shutdown initiated.")
        shutdown_failed = False

        if app.state.gemini_client is not None:
            try:
                await disconnect_to_gemini(app.state.gemini_client)
            except Exception:
                shutdown_failed = True
                logger.exception("Gemini client shutdown failed.")

        if app.state.groq_client is not None:
            try:
                await disconnect_to_groq(app.state.groq_client)
            except Exception:
                shutdown_failed = True
                logger.exception("Groq client shutdown failed.")

        if app.state.mongodb_client is not None:
            try:
                await disconnect_from_mongodb(app.state.mongodb_client)
                logger.info("MongoDB connection closed.")
            except Exception:
                shutdown_failed = True
                logger.exception("MongoDB disconnection failed.")

        if shutdown_failed:
            logger.error("NOVA Server shutdown completed with errors.")
        else:
            logger.info("NOVA Server shutdown completed.")
        logger.info("================Server Stopped================")
