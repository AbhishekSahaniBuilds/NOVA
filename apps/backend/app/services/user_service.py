import logging
from datetime import datetime, timezone

from app.core.security import hash_password, verify_password
from app.database import (
    conversation_operations,
    message_operations,
    user_context_operations,
    user_operations,
    user_settings_operations,
)
from app.services import strip_provider_metadata

logger = logging.getLogger(__name__)


def public_user(user):
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "created_at": user["created_at"].isoformat(),
        "updated_at": user["updated_at"].isoformat(),
    }


async def update_user_profile(database, current_user, update_data):
    changes = {}
    password_changed = False

    username = update_data.get("username")
    current_password = update_data.get("current_password")
    new_password = update_data.get("new_password")

    if username is not None:
        existing_user = await user_operations.get_user_by_username(
            database=database,
            username=username,
        )

        if existing_user.get("success"):
            if existing_user["user"]["_id"] != current_user["_id"]:
                return {
                    "success": False,
                    "error": "Username already exists",
                }

        elif existing_user.get("error") != "User does not exist":
            return strip_provider_metadata(existing_user)

        changes["username"] = username

    if (current_password is None) != (new_password is None):
        return {
            "success": False,
            "error": "Both current password and new password are required",
        }

    if current_password is not None and new_password is not None:
        if not new_password:
            return {
                "success": False,
                "error": "New password cannot be empty",
            }

        password_response = await verify_password(
            password=current_password,
            password_hash=current_user["password_hash"],
        )

        if not password_response.get("success"):
            return strip_provider_metadata(password_response)

        if not password_response.get("is_valid"):
            return {
                "success": False,
                "error": "Current password is incorrect",
            }

        hash_response = await hash_password(new_password)

        if not hash_response.get("success"):
            return strip_provider_metadata(hash_response)

        changes["password_hash"] = hash_response["hashed_password"]
        password_changed = True

    if not changes:
        return {
            "success": False,
            "error": "No changes provided",
        }

    changes["updated_at"] = datetime.now(timezone.utc)

    result = await user_operations.update_user(
        database=database,
        user_id=current_user["_id"],
        update_data=changes,
        revoke_sessions=password_changed,
    )

    if not result.get("success"):
        return strip_provider_metadata(result)

    return {
        "success": True,
        "user": public_user(result["user"]),
    }


async def delete_user_profile(database, user, current_password: str):
    user_id = user["_id"]

    if not current_password:
        return {
            "success": False,
            "error": "Current password is required",
        }

    password_response = await verify_password(
        password=current_password,
        password_hash=user["password_hash"],
    )
    if not password_response.get("success"):
        return strip_provider_metadata(password_response)

    if not password_response.get("is_valid"):
        return {
            "success": False,
            "error": "Current password is incorrect",
        }

    async def delete_profile_transaction(session):
        message_response = await message_operations.delete_user_messages(
            database=database,
            user_id=user_id,
            session=session,
        )
        if not message_response.get("success"):
            raise RuntimeError(
                message_response.get("error", "Failed to delete user messages")
            )

        conversation_response = await conversation_operations.delete_user_conversations(
            database=database,
            user_id=user_id,
            session=session,
        )
        if not conversation_response.get("success"):
            raise RuntimeError(
                conversation_response.get(
                    "error", "Failed to delete user conversations"
                )
            )

        context_response = await user_context_operations.delete_user_context(
            database=database,
            user_id=user_id,
            session=session,
        )
        if not context_response.get("success"):
            raise RuntimeError(
                context_response.get("error", "Failed to delete user context")
            )
        settings_response = await user_settings_operations.delete_user_settings(
            database=database, user_id=user_id, session=session
        )
        if not settings_response.get("success"):
            raise RuntimeError(
                settings_response.get("error", "Failed to delete user settings")
            )

        user_response = await user_operations.delete_user(
            database=database,
            user_id=user_id,
            session=session,
        )
        if not user_response.get("success"):
            raise RuntimeError(user_response.get("error", "Failed to delete user"))

        return message_response, conversation_response

    try:
        async with database.client.start_session() as session:
            message_response, conversation_response = await session.with_transaction(
                delete_profile_transaction
            )

    except Exception:
        logger.exception("Failed to delete user profile and associated data.")
        return {
            "success": False,
            "error": "User cleanup failed",
        }

    return {
        "success": True,
        "deleted_user_id": str(user_id),
        "deleted_messages": message_response.get("deleted_count", 0),
        "deleted_conversations": conversation_response.get("deleted_count", 0),
        "message": "User account deleted successfully",
    }
