import logging
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database import conversation_operations
from app.database.collections import get_messages_collection
from app.database.models import MessagesDatabaseModel

logger = logging.getLogger(__name__)


async def create_message(database, message_data: MessagesDatabaseModel):
    try:
        conversation_response = await conversation_operations.get_conversation_by_id(
            database=database,
            conversation_id=message_data.conversation_id,
            user_id=message_data.user_id,
        )

        if not conversation_response.get("success"):
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Conversation does not exist",
            }

        message_document = message_data.model_dump(by_alias=True)

        result = await get_messages_collection(database).insert_one(message_document)

        return {
            "provider": "mongodb",
            "success": True,
            "message_id": str(result.inserted_id),
        }

    except DuplicateKeyError:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Message already exists",
        }

    except Exception:
        logger.exception("Failed to create message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to create message",
        }


async def get_message_by_id(
    database,
    message_id: ObjectId,
    conversation_id: ObjectId,
    user_id: ObjectId,
):
    try:
        message = await get_messages_collection(database).find_one(
            {
                "_id": message_id,
                "conversation_id": conversation_id,
                "user_id": user_id,
            }
        )

        if message is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Message does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "message": message,
        }

    except Exception:
        logger.exception("Failed to retrieve message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve message",
        }


async def get_conversation_messages(
    database,
    conversation_id: ObjectId,
    user_id: ObjectId,
    skip: int = 0,
    limit: int = 50,
):
    try:
        if skip < 0 or limit < 1 or limit > 100:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid pagination parameters",
            }

        messages = await (
            get_messages_collection(database)
            .find(
                {
                    "user_id": user_id,
                    "conversation_id": conversation_id,
                }
            )
            .sort([("created_at", 1), ("_id", 1)])
            .skip(skip)
            .limit(limit)
            .to_list(length=limit)
        )

        return {
            "provider": "mongodb",
            "success": True,
            "messages": messages,
            "skip": skip,
            "limit": limit,
        }

    except Exception:
        logger.exception("Failed to retrieve conversation messages")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve messages",
        }


async def update_message(
    database,
    message_id: ObjectId,
    conversation_id: ObjectId,
    user_id: ObjectId,
    update_data: dict,
):
    try:
        allowed_fields = {"content"}

        update_document = {
            key: value for key, value in update_data.items() if key in allowed_fields
        }

        if not update_document:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "No valid update data provided",
            }

        if any(
            not isinstance(value, str) or not value.strip()
            for value in update_document.values()
        ):
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Message content must be a non-empty string",
            }

        update_document["updated_at"] = datetime.now(timezone.utc)

        result = await get_messages_collection(database).find_one_and_update(
            filter={
                "_id": message_id,
                "conversation_id": conversation_id,
                "user_id": user_id,
            },
            update={"$set": update_document},
            return_document=ReturnDocument.AFTER,
        )

        if result is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Message does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "message": result,
        }

    except Exception:
        logger.exception("Failed to update message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update message",
        }


async def delete_message(
    database,
    message_id: ObjectId,
    conversation_id: ObjectId,
    user_id: ObjectId,
):
    try:
        result = await get_messages_collection(database).delete_one(
            {
                "_id": message_id,
                "conversation_id": conversation_id,
                "user_id": user_id,
            }
        )

        if result.deleted_count == 0:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Message does not exist",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "deleted_message_id": str(message_id),
        }

    except Exception:
        logger.exception("Failed to delete message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete message",
        }


async def delete_conversation_messages(
    database,
    conversation_id: ObjectId,
    user_id: ObjectId,
):
    try:
        result = await get_messages_collection(database).delete_many(
            {
                "user_id": user_id,
                "conversation_id": conversation_id,
            }
        )

        return {
            "provider": "mongodb",
            "success": True,
            "deleted_count": result.deleted_count,
        }

    except Exception:
        logger.exception("Failed to delete conversation messages")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete conversation messages",
        }


async def delete_user_messages(database, user_id: ObjectId, session=None):
    try:
        result = await get_messages_collection(database).delete_many(
            {"user_id": user_id},
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "deleted_count": result.deleted_count,
        }

    except Exception:
        logger.exception("Failed to delete user messages")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete user messages",
        }
