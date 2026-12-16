import logging
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.database.collections import get_users_collection
from app.database.models import UserDatabaseModel

logger = logging.getLogger(__name__)


async def create_user(database, user_data: UserDatabaseModel, session=None):
    try:
        user_document = user_data.model_dump(by_alias=True)

        result = await get_users_collection(database).insert_one(
            user_document,
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "user_id": result.inserted_id,
        }

    except DuplicateKeyError:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Username already exists",
        }

    except Exception:
        logger.exception("Failed to create user.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to create user",
        }


async def get_user_by_username(database, username: str):
    try:
        user = await get_users_collection(database).find_one({"username": username})

        if user is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "user": user,
        }

    except Exception:
        logger.exception("Failed to retrieve user by username.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve user",
        }


async def get_user_by_id(database, user_id: ObjectId):
    try:
        user = await get_users_collection(database).find_one({"_id": user_id})

        if user is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "user": user,
        }

    except Exception:
        logger.exception("Failed to retrieve user by ID.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve user",
        }


async def update_user(
    database,
    user_id: ObjectId,
    update_data: dict,
    revoke_sessions: bool = False,
):
    try:
        allowed_fields = {"username", "password_hash"}

        updates = {
            key: value for key, value in update_data.items() if key in allowed_fields
        }

        if not updates:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "No valid fields provided for update",
            }

        updates["updated_at"] = datetime.now(timezone.utc)

        update_query = {"$set": updates}

        if revoke_sessions:
            update_query["$inc"] = {"token_version": 1}

        user_collection = get_users_collection(database)

        result = await user_collection.update_one(
            {"_id": user_id},
            update_query,
        )

        if result.matched_count == 0:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User does not exist",
            }

        user = await user_collection.find_one({"_id": user_id})

        return {
            "provider": "mongodb",
            "success": True,
            "user": user,
        }

    except DuplicateKeyError:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Username already exists",
        }

    except Exception:
        logger.exception("Failed to update user.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update user",
        }


async def increment_token_version(database, user_id: ObjectId):
    try:
        result = await get_users_collection(database).update_one(
            {"_id": user_id},
            {
                "$inc": {"token_version": 1},
                "$set": {"updated_at": datetime.now(timezone.utc)},
            },
        )

        if result.matched_count == 0:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
        }

    except Exception:
        logger.exception("Failed to invalidate user sessions.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to invalidate user sessions",
        }


async def delete_user(database, user_id: ObjectId, session=None):
    try:
        result = await get_users_collection(database).delete_one(
            {"_id": user_id},
            session=session,
        )

        if result.deleted_count == 0:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "deleted_user_id": str(user_id),
        }

    except Exception:
        logger.exception("Failed to delete user.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete user",
        }
