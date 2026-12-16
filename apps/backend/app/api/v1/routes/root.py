from fastapi import APIRouter, Response

router = APIRouter()


@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)


@router.get(
    "/",
    summary="Describe the NOVA API v1",
    description="Return basic API metadata and links to health and documentation.",
)
async def root():
    return {
        "name": "NOVA",
        "full_name": "Neural Omni Vector Assistant",
        "description": "Backend API for NOVA",
        "version": "v1",
        "status": "running",
        "health": "/v1/health",
    }
