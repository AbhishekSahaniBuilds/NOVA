import logging
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database.collections import get_conversations_collection
from app.database.models import ConversationsDatabaseModel

logger = logging.getLogger(__name__)


async def create_conversation(database, conversation_data: ConversationsDatabaseModel):
    try:
        conversation_document = conversation_data.model_dump(by_alias=True)

        result = await get_conversations_collection(database).insert_one(
            conversation_document
        )

        return {
            "provider": "mongodb",
            "success": True,
            "conversation_id": str(result.inserted_id),
        }

    except DuplicateKeyError:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Conversation already exists",
        }

    except Exception:
        logger.exception("Failed to create conversation")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to create conversation",
        }


async def get_conversation_by_id(
    database,
    conversation_id: ObjectId,
    user_id: ObjectId,
):
    try:
        conversation = await get_conversations_collection(database).find_one(
            {
                "_id": conversation_id,
                "user_id": user_id,
            }
        )

        if conversation is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Conversation does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "conversation": conversation,
        }

    except Exception:
        logger.exception("Failed to retrieve conversation")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve conversation",
        }


async def get_user_conversations(
    database,
    user_id: ObjectId,
    skip: int = 0,
    limit: int = 20,
):
    try:
        if skip < 0 or limit < 1 or limit > 100:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid pagination parameters",
            }

        conversations = (
            await get_conversations_collection(database)
            .find({"user_id": user_id})
            .sort("updated_at", -1)
            .skip(skip)
            .limit(limit)
            .to_list(length=limit)
        )

        return {
            "provider": "mongodb",
            "success": True,
            "conversations": conversations,
            "skip": skip,
            "limit": limit,
        }

    except Exception:
        logger.exception("Failed to retrieve user conversations")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve conversations",
        }


async def update_conversation(
    database,
    conversation_id: ObjectId,
    user_id: ObjectId,
    update_data: dict,
):
    try:
        allowed_fields = {"title", "is_archived"}

        update_document = {
            key: value for key, value in update_data.items() if key in allowed_fields
        }

        if not update_document:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "No valid update data provided",
            }

        if any(value is None for value in update_document.values()):
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Update values cannot be null",
            }

        update_document["updated_at"] = datetime.now(timezone.utc)

        result = await get_conversations_collection(database).find_one_and_update(
            filter={
                "_id": conversation_id,
                "user_id": user_id,
            },
            update={"$set": update_document},
            return_document=ReturnDocument.AFTER,
        )

        if result is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Conversation does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "conversation": result,
        }

    except Exception:
        logger.exception("Failed to update conversation")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update conversation",
        }


async def update_conversation_timestamp(
    database,
    conversation_id: ObjectId,
    user_id: ObjectId,
):
    try:
        result = await get_conversations_collection(database).update_one(
            {
                "_id": conversation_id,
                "user_id": user_id,
            },
            {
                "$set": {
                    "updated_at": datetime.now(timezone.utc),
                }
            },
        )

        if result.matched_count == 0:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Conversation does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
        }

    except Exception:
        logger.exception("Failed to update conversation timestamp")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update conversation timestamp",
        }


async def delete_conversation(
    database,
    conversation_id: ObjectId,
    user_id: ObjectId,
):
    try:
        result = await get_conversations_collection(database).delete_one(
            {
                "_id": conversation_id,
                "user_id": user_id,
            }
        )

        if result.deleted_count == 0:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Conversation does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "deleted_conversation_id": str(conversation_id),
        }

    except Exception:
        logger.exception("Failed to delete conversation")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete conversation",
        }


async def delete_user_conversations(database, user_id: ObjectId, session=None):
    try:
        result = await get_conversations_collection(database).delete_many(
            {"user_id": user_id},
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "deleted_count": result.deleted_count,
        }

    except Exception:
        logger.exception("Failed to delete user conversations")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete user conversations",
        }
