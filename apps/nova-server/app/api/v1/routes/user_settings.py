from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas import user_settings as user_settings_schema
from app.services import user_settings_service

router = APIRouter()


def handle_service_error(result: dict):
    error = result.get("error")

    if error == "Invalid user ID":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    if error == "User settings do not exist":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error,
        )

    if error in {
        "No update data provided",
        "No valid update data provided",
        "Update values cannot be null",
        "Invalid settings data",
    }:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=error or "User settings operation failed",
    )


def get_database(request: Request):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )

    return database


def get_user_id(current_user: dict):
    user_id = (
        current_user.get("_id") or current_user.get("id") or current_user.get("user_id")
    )

    if isinstance(user_id, ObjectId):
        return user_id

    if user_id is not None and ObjectId.is_valid(str(user_id)):
        return ObjectId(str(user_id))

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authenticated user",
    )


@router.get(
    "/",
    summary="Get user settings",
    description="Retrieve the authenticated user's persisted settings.",
)
async def get_settings(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)
    user_id = get_user_id(current_user)

    result = await user_settings_service.get_user_settings(
        database=database,
        user_id=user_id,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "settings": result.get("settings"),
    }


@router.patch(
    "/",
    summary="Update user settings",
    description="Partially update settings sections for the authenticated user.",
)
async def update_settings(
    request: Request,
    body: user_settings_schema.UpdateUserSettingsSchema,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)
    user_id = get_user_id(current_user)

    update_data = body.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    result = await user_settings_service.update_user_settings(
        database=database,
        user_id=user_id,
        new_settings=update_data,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "settings": result.get("settings"),
    }
