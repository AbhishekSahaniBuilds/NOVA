from bson import ObjectId
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_token
from app.database.user_operations import get_user_by_id

bearer_scheme = HTTPBearer(auto_error=False)


async def _authenticate_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials,
):
    token_response = decode_token(
        token=credentials.credentials,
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
    user_id = ObjectId(payload["sub"])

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


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return await _authenticate_user(
        request=request,
        credentials=credentials,
    )


async def get_optional_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None:
        return None

    return await _authenticate_user(
        request=request,
        credentials=credentials,
    )
