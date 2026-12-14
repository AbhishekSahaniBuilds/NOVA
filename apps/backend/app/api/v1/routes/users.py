from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas import user as user_schema
from app.services import user_service

router = APIRouter()


def handle_user_service_error(result: dict):
    error = result.get("error")

    if error == "Username already exists":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=error,
        )

    if error in {
        "Both current password and new password are required",
        "New password cannot be empty",
        "Current password is incorrect",
        "No changes provided",
    }:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="User operation failed",
    )


@router.get(
    "/me",
    summary="Get the current user",
    description="Retrieve public profile information for the authenticated user.",
)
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


@router.patch(
    "/me",
    summary="Update the current user",
    description="Partially update the authenticated user's username or password.",
)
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

    if not response.get("success"):
        handle_user_service_error(response)

    return response


@router.delete(
    "/me",
    summary="Delete the current user",
    description="Delete the authenticated user and associated persisted data.",
)
async def delete_user(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    database = getattr(request.app.state, "mongodb_database", None)
    response = await user_service.delete_user_profile(
        database=database, user=current_user
    )

    if not response.get("success"):
        handle_user_service_error(response)

    return response
