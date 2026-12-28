from fastapi import APIRouter, Depends

from app.api.v1.dependencies.frontend import get_frontend_context

from app.api.v1.routes import (
    auth,
    chat,
    conversations,
    health,
    root,
    user_settings,
    users,
)

v1_api_router = APIRouter(
    dependencies=[Depends(get_frontend_context)],
)

v1_api_router.include_router(root.router, tags=["Root"])
v1_api_router.include_router(health.router, prefix="/health", tags=["Health"])
v1_api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])

v1_api_router.include_router(auth.router, prefix="/auth", tags=["Authorization"])
v1_api_router.include_router(users.router, prefix="/users", tags=["Users"])

v1_api_router.include_router(
    conversations.router,
    prefix="/conversations",
    tags=["Conversations"],
)

v1_api_router.include_router(
    user_settings.router, prefix="/settings", tags=["User Settings"]
)
