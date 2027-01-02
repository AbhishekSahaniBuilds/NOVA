from app.api.v1.router import v1_api_router
from fastapi import APIRouter

api_router = APIRouter()

api_router.include_router(v1_api_router, prefix="/v1", tags=["v1"])
