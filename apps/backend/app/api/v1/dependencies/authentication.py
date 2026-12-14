from bson import ObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_token
from app.database.user_operations import get_user_by_id

bearer_scheme = HTTPBearer(auto_error=False)

ACCESS_TOKEN_COOKIE = "user_session"


async def _authenticate_user(
    request: Request,
    token: str,
):
    token_response = decode_token(
        token=token,
        expected_type="access",
    )

    if not token_response.get("success"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=token_response.get("error", "Invalid authentication token"),
            headers={"WWW-Authenticate": "Bearer"},
        )

    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable",
        )

    payload = token_response["payload"]

    try:
        user_id = ObjectId(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_response = await get_user_by_id(
        database=database,
        user_id=user_id,
    )

    if not user_response.get("success"):
        if user_response.get("error") == "User does not exist":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account no longer exists",
                headers={"WWW-Authenticate": "Bearer"},
            )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to verify user account",
        )

    user = user_response["user"]

    token_version = payload.get("token_version", 0)
    current_version = user.get("token_version", 0)

    if type(current_version) is not int or token_version != current_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is no longer valid. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def _get_access_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> str | None:
    if credentials is not None:
        return credentials.credentials

    return request.cookies.get(ACCESS_TOKEN_COOKIE)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    token = _get_access_token(request, credentials)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return await _authenticate_user(
        request=request,
        token=token,
    )


async def get_optional_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    token = _get_access_token(request, credentials)

    if not token:
        return None

    return await _authenticate_user(
        request=request,
        token=token,
    )
