from datetime import datetime, timezone

from bson import ObjectId

from app.api.v1.schemas.auth import LoginUserSchema, RegisterUserSchema
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database import (
    models,
    user_context_operations,
    user_operations,
    user_settings_operations,
)


async def register_user(database, user_raw_data: RegisterUserSchema):
    existing_user = await user_operations.get_user_by_username(
        database=database,
        username=user_raw_data.username,
    )

    if existing_user.get("success"):
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Username already exists",
        }

    if existing_user.get("error") != "User does not exist":
        return existing_user

    password_response = await hash_password(user_raw_data.password)

    if not password_response.get("success"):
        return {
            "provider": "mongodb",
            "success": False,
            "error": password_response.get("error"),
        }

    created_at = datetime.now(timezone.utc)

    user_data = models.UserDatabaseModel(
        username=user_raw_data.username,
        password_hash=password_response["hashed_password"],
        token_version=0,
        created_at=created_at,
        updated_at=created_at,
    )

    response = await user_operations.create_user(
        database=database,
        user_data=user_data,
    )

    if not response.get("success"):
        return response

    context_data = models.UserContextDatabaseModel(
        user_id=response["user_id"],
    )

    await user_context_operations.create_user_context(
        database=database,
        context=context_data,
    )
    settings_data = models.UserSettingsDatabaseModel(user_id=response["user_id"])
    await user_settings_operations.create_user_settings(
        database=database, settings=settings_data
    )

    return {
        "provider": "mongodb",
        "success": True,
        "user_id": response["user_id"],
        "message": "User registered successfully",
    }


async def login_user(database, user_raw_data: LoginUserSchema):
    user_response = await user_operations.get_user_by_username(
        database=database,
        username=user_raw_data.username,
    )

    if not user_response.get("success"):
        if user_response.get("error") == "User does not exist":
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid username or password",
            }

        return user_response

    user = user_response["user"]

    password_response = await verify_password(
        password=user_raw_data.password,
        password_hash=user["password_hash"],
    )

    if not password_response.get("success"):
        return password_response

    if not password_response.get("is_valid"):
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Invalid username or password",
        }

    if password_response.get("needs_rehash"):
        new_password_response = await hash_password(user_raw_data.password)

        if not new_password_response.get("success"):
            return new_password_response

        update_response = await user_operations.update_user(
            database=database,
            user_id=user["_id"],
            update_data={
                "password_hash": new_password_response["hashed_password"],
            },
        )

        if not update_response.get("success"):
            return update_response

    token_version = user.get("token_version", 0)

    access_response = create_access_token(
        str(user["_id"]),
        token_version,
    )

    if not access_response.get("success"):
        return access_response

    refresh_response = create_refresh_token(
        str(user["_id"]),
        token_version,
    )

    if not refresh_response.get("success"):
        return refresh_response

    return {
        "provider": "mongodb",
        "success": True,
        "user_id": str(user["_id"]),
        "tokens": {
            "access_token": access_response["access_token"],
            "refresh_token": refresh_response["refresh_token"],
        },
        "message": "Login successful",
    }


async def refresh_access_token(database, refresh_token: str):
    token_response = decode_token(
        token=refresh_token,
        expected_type="refresh",
    )

    if not token_response.get("success"):
        return {
            "provider": "mongodb",
            "success": False,
            "error": token_response.get("error"),
        }

    payload = token_response["payload"]
    user_id = ObjectId(payload["sub"])

    user_response = await user_operations.get_user_by_id(
        database=database,
        user_id=user_id,
    )

    if not user_response.get("success"):
        if user_response.get("error") == "User does not exist":
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User session is no longer valid",
            }

        return user_response

    user = user_response["user"]

    token_version = payload.get("token_version", 0)
    current_version = user.get("token_version", 0)

    if type(current_version) is not int or token_version != current_version:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "User session is no longer valid",
        }

    access_response = create_access_token(
        str(user_id),
        current_version,
    )

    if not access_response.get("success"):
        return access_response

    return {
        "provider": "mongodb",
        "success": True,
        "tokens": {
            "access_token": access_response["access_token"],
        },
        "message": "Access token refreshed successfully",
    }


async def logout_user(database, user_id: ObjectId):
    response = await user_operations.increment_token_version(
        database=database,
        user_id=user_id,
    )

    if not response.get("success"):
        return response

    return {
        "provider": "mongodb",
        "success": True,
        "message": "Logged out successfully",
    }
