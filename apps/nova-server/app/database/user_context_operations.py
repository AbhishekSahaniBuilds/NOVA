import logging

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database.collections import get_user_context_collection
from app.database.models import UserContext, UserContextDatabaseModel

logger = logging.getLogger(__name__)


async def create_user_context(database, context: UserContextDatabaseModel, session=None):
    try:
        context_document = context.model_dump(by_alias=True)
        result = await get_user_context_collection(database).insert_one(
            context_document,
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "user_id": context.user_id,
            "user_context_id": result.inserted_id,
        }

    except DuplicateKeyError:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "User context already exists.",
        }

    except Exception:
        logger.exception("Failed to create user context.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to create user context.",
        }


async def get_user_context(database, user_id: ObjectId):
    try:
        context = UserContextDatabaseModel(user_id=user_id)
        context_document = context.model_dump(by_alias=True)

        user_context = await get_user_context_collection(database).find_one_and_update(
            {"user_id": user_id},
            {"$setOnInsert": context_document},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "user_context": user_context,
        }

    except DuplicateKeyError:
        user_context = await get_user_context_collection(database).find_one(
            {"user_id": user_id}
        )

        if user_context is not None:
            return {
                "provider": "mongodb",
                "success": True,
                "user_context": user_context,
            }

        logger.exception("Duplicate context creation could not be resolved.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve user context.",
        }

    except Exception:
        logger.exception("Failed to retrieve user context.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve user context.",
        }


async def update_user_context(
    database,
    user_id: ObjectId,
    new_context: UserContext,
):
    try:
        user_context = await get_user_context_collection(database).find_one_and_update(
            {"user_id": user_id},
            {"$set": {"context": new_context.model_dump()}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

        if user_context is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User context could not be updated.",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "user_context": user_context,
        }

    except Exception:
        logger.exception("Failed to update user context.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update user context.",
        }


async def delete_user_context(database, user_id: ObjectId, session=None):
    try:
        user_context = await get_user_context_collection(database).find_one_and_delete(
            {"user_id": user_id},
            session=session,
        )

        if user_context is None:
            return {
                "provider": "mongodb",
                "success": True,
                "user_context": None,
            }

        return {
            "provider": "mongodb",
            "success": True,
            "user_context": user_context,
        }

    except Exception:
        logger.exception("Failed to delete user context.")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete user context.",
        }
