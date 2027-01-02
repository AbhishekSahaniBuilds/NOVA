from fastapi import APIRouter

router = APIRouter(tags=["Server"])


@router.get(
    "/",
    summary="Server Information",
)
async def root():
    return {
        "name": "NOVA Server",
        "message": "One Intelligence. Infinite Control.",
        "version": "1.0.0",
        "docs": "/docs",
    }


@router.get(
    "/health",
    summary="Server Health Check",
)
async def health():
    return {
        "status": "ok",
        "service": "NOVA Server",
    }
