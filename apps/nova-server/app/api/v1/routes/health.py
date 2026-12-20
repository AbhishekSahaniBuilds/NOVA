from fastapi import APIRouter, Request

from app.core.config import settings

router = APIRouter()


@router.get(
    "/",
    summary="Check NOVA Server health",
    description="Report application status and connectivity for required services.",
)
async def health_check(request: Request):
    mongodb_status = (
        "connected"
        if request.app.state.mongodb_database is not None
        else "disconnected"
    )

    groq_status = (
        "connected" if request.app.state.groq_client is not None else "disconnected"
    )

    google_status = (
        "connected" if request.app.state.gemini_client is not None else "disconnected"
    )

    services = {
        "mongodb": mongodb_status,
        "groq": groq_status,
        "google": google_status,
    }

    required_services = ["mongodb", "groq"]

    status = (
        "ok"
        if all(services[service] == "connected" for service in required_services)
        else "down"
    )

    return {
        "status": status,
        "application": "NOVA",
        "environment": settings.app_env,
        "version": "v1",
        "services": services,
    }
