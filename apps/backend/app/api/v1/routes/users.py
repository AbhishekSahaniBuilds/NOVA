from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas import user as user_schema
from app.services import user_service

router = APIRouter()


@router.get("/me")
async def get_user(
    current_user: dict = Depends(get_current_user),
):
    return {
        "success": True,
        "user": {
            "id": str(current_user["_id"]),
            "username": current_user["username"],
            "created_at": current_user["created_at"],
            "updated_at": current_user["updated_at"],
        },
    }


@router.patch("/me")
async def update_user(
    request: Request,
    body: user_schema.UpdateUserSchema,
    current_user: dict = Depends(get_current_user),
):
    database = getattr(request.app.state, "mongodb_database", None)

    response = await user_service.update_user_profile(
        database=database,
        current_user=current_user,
        update_data=body.model_dump(exclude_unset=True),
    )

    return response


@router.delete("/me")
async def delete_user(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    database = getattr(request.app.state, "mongodb_database", None)
    response = await user_service.delete_user_profile(
        database=database, user=current_user
    )
    return response
