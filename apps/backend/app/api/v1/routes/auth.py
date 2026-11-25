from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas import auth
from app.services import auth_service

router = APIRouter()


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(
    request: Request,
    body: auth.RegisterUserSchema,
):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    response = await auth_service.register_user(
        database=database,
        user_raw_data=body,
    )

    if not response.get("success"):
        error = response.get("error", "Registration failed")

        if error == "Username already exists":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=error,
            )

        if error in {
            "Failed to create user",
            "Failed to retrieve user",
        }:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database operation failed",
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error,
        )

    return {
        "success": True,
        "user_id": str(response["user_id"]),
        "message": response["message"],
    }


@router.post("/login", status_code=status.HTTP_200_OK)
async def login_user(
    request: Request,
    body: auth.LoginUserSchema,
):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    response = await auth_service.login_user(
        database=database,
        user_raw_data=body,
    )

    if not response.get("success"):
        error = response.get("error", "Login failed")

        if error == "Invalid username or password":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error,
                headers={"WWW-Authenticate": "Bearer"},
            )

        if error in {
            "Failed to retrieve user",
            "Failed to update user",
        }:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database operation failed",
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error,
        )

    return {
        "success": True,
        "user_id": str(response["user_id"]),
        "tokens": response["tokens"],
        "message": response["message"],
    }


@router.post("/refresh", status_code=status.HTTP_200_OK)
async def refresh_access_token(
    request: Request,
    body: auth.RefreshTokenSchema,
):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    response = await auth_service.refresh_access_token(
        database=database,
        refresh_token=body.refresh_token,
    )

    if not response.get("success"):
        error = response.get("error", "Token refresh failed")

        if error in {
            "Token has expired",
            "Invalid token",
            "Invalid token type",
            "Invalid user ID",
            "Invalid token version",
            "User session is no longer valid",
        }:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error,
            )

        if error in {
            "Failed to retrieve user",
        }:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database operation failed",
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error,
        )

    return {
        "success": True,
        "tokens": response["tokens"],
        "message": response["message"],
    }


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout_user(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    response = await auth_service.logout_user(
        database=database,
        user_id=current_user["_id"],
    )

    if not response.get("success"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=response.get("error", "Logout failed"),
        )

    return {
        "success": True,
        "message": response["message"],
    }
