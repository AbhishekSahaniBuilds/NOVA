from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas import auth
from app.core.config import settings
from app.core.security import decode_token
from app.database.user_operations import get_user_by_id
from app.services import auth_service
from bson import ObjectId
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status

router = APIRouter()

REFRESH_COOKIE_NAME = "user_session"
REFRESH_COOKIE_PATH = "/api/v1/auth"


def _secure_refresh_cookie() -> bool:
    return settings.app_env.strip().lower() not in {
        "development",
        "local",
        "test",
    }


def _refresh_cookie_samesite() -> str:
    return "none" if _secure_refresh_cookie() else "lax"


def set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=_secure_refresh_cookie(),
        samesite=_refresh_cookie_samesite(),
        path=REFRESH_COOKIE_PATH,
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=_secure_refresh_cookie(),
        samesite=_refresh_cookie_samesite(),
    )


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=auth.RegisterResponse,
    summary="Register a NOVA user",
    description="Create a new user account and initialize its context and settings.",
    responses={
        409: {"description": "The username is already in use."},
        503: {"description": "A database operation failed."},
    },
)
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
            "Failed to create user account",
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


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=auth.LoginResponse,
    summary="Log in a NOVA user",
    description="Validate credentials and issue an access token plus a refresh cookie.",
    responses={
        401: {"description": "Credentials are invalid."},
        503: {"description": "A database operation failed."},
    },
)
async def login_user(
    request: Request,
    response: Response,
    body: auth.LoginUserSchema,
):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    result = await auth_service.login_user(
        database=database,
        user_raw_data=body,
    )

    if not result.get("success"):
        error = result.get("error", "Login failed")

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

    tokens = result["tokens"]

    set_refresh_cookie(
        response=response,
        refresh_token=tokens["refresh_token"],
    )

    return {
        "success": True,
        "user_id": str(result["user_id"]),
        "tokens": {
            "access_token": tokens["access_token"],
        },
        "message": result["message"],
    }


@router.post(
    "/refresh",
    status_code=status.HTTP_200_OK,
    response_model=auth.RefreshResponse,
    summary="Refresh the access token",
    description="Use the authenticated refresh cookie to issue a new access token.",
    responses={
        401: {"description": "The refresh session is missing or invalid."},
        503: {"description": "A database operation failed."},
    },
)
async def refresh_access_token(
    request: Request,
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
):
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is missing",
        )

    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    result = await auth_service.refresh_access_token(
        database=database,
        refresh_token=refresh_token,
    )

    if not result.get("success"):
        error = result.get("error", "Token refresh failed")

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

        if error == "Failed to retrieve user":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database operation failed",
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error,
        )

    tokens = result["tokens"]

    if tokens.get("refresh_token"):
        set_refresh_cookie(
            response=response,
            refresh_token=tokens["refresh_token"],
        )

    return {
        "success": True,
        "tokens": {
            "access_token": tokens["access_token"],
        },
        "message": result["message"],
    }


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    response_model=auth.LogoutResponse,
    summary="Log out the current session",
    description="Invalidate the refresh session and clear the refresh cookie.",
    responses={
        401: {"description": "The refresh session is missing or invalid."},
        503: {"description": "The logout operation failed."},
    },
)
async def logout_user(
    request: Request,
    response: Response,
    refresh_token: str | None = Cookie(
        default=None,
        alias=REFRESH_COOKIE_NAME,
    ),
):
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh session is missing",
        )

    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is unavailable",
        )

    token_response = decode_token(
        token=refresh_token,
        expected_type="refresh",
    )

    if not token_response.get("success"):
        clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=token_response.get("error", "Invalid refresh token"),
        )

    payload = token_response["payload"]

    try:
        user_id = ObjectId(payload["sub"])
    except Exception:
        clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user_response = await get_user_by_id(
        database=database,
        user_id=user_id,
    )

    if not user_response.get("success"):
        clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session is no longer valid",
        )

    user = user_response["user"]
    token_version = payload.get("token_version", 0)
    current_version = user.get("token_version", 0)

    if type(current_version) is not int or token_version != current_version:
        clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User session is no longer valid",
        )

    result = await auth_service.logout_user(
        database=database,
        user_id=user_id,
    )

    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.get("error", "Logout failed"),
        )

    clear_refresh_cookie(response)

    return {
        "success": True,
        "message": result["message"],
    }
