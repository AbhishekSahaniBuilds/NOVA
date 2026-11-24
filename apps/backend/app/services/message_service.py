import logging

from bson import ObjectId

from app.api.v1.schemas.messages import CreateMessageSchema
from app.database import message_operations
from app.database.models import MessagesDatabaseModel

logger = logging.getLogger(__name__)


def serialize_message(message: dict) -> dict:
    serialized_message = message.copy()
    serialized_message["_id"] = str(serialized_message["_id"])
    serialized_message["conversation_id"] = str(serialized_message["conversation_id"])
    serialized_message["user_id"] = str(serialized_message["user_id"])
    return serialized_message


def convert_object_id(value: str):
    if not ObjectId.is_valid(value):
        return None

    return ObjectId(value)


async def create_message(
    database,
    current_user: dict,
    conversation_id: str,
    message_data: CreateMessageSchema,
):
    try:
        conversation_object_id = convert_object_id(conversation_id)

        if conversation_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid conversation ID",
            }

        message_document = MessagesDatabaseModel(
            conversation_id=conversation_object_id,
            user_id=current_user["_id"],
            role=message_data.role,
            content=message_data.content,
        )

        result = await message_operations.create_message(
            database=database,
            message_data=message_document,
        )

        return result

    except Exception:
        logger.exception("Failed to create message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to create message",
        }


async def get_message(
    database,
    current_user: dict,
    conversation_id: str,
    message_id: str,
):
    try:
        conversation_object_id = convert_object_id(conversation_id)
        message_object_id = convert_object_id(message_id)

        if conversation_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid conversation ID",
            }

        if message_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid message ID",
            }

        result = await message_operations.get_message_by_id(
            database=database,
            message_id=message_object_id,
            conversation_id=conversation_object_id,
            user_id=current_user["_id"],
        )

        if result.get("success"):
            result["message"] = serialize_message(result["message"])

        return result

    except Exception:
        logger.exception("Failed to retrieve message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve message",
        }


async def get_conversation_messages(
    database,
    conversation_id: str,
    current_user: dict,
    skip: int = 0,
    limit: int = 20,
):
    try:
        conversation_object_id = convert_object_id(conversation_id)

        if conversation_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid conversation ID",
            }

        if skip < 0 or limit < 1 or limit > 100:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid pagination parameters",
            }

        result = await message_operations.get_conversation_messages(
            database=database,
            conversation_id=conversation_object_id,
            user_id=current_user["_id"],
            skip=skip,
            limit=limit,
        )

        if result.get("success"):
            result["messages"] = [
                serialize_message(message) for message in result["messages"]
            ]

        return result

    except Exception:
        logger.exception("Failed to retrieve conversation messages")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve messages",
        }


async def update_message(
    database,
    current_user: dict,
    conversation_id: str,
    message_id: str,
    update_data: dict,
):
    try:
        conversation_object_id = convert_object_id(conversation_id)
        message_object_id = convert_object_id(message_id)

        if conversation_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid conversation ID",
            }

        if message_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid message ID",
            }

        if not update_data:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "No update data provided",
            }

        result = await message_operations.update_message(
            database=database,
            message_id=message_object_id,
            conversation_id=conversation_object_id,
            user_id=current_user["_id"],
            update_data=update_data,
        )

        if result.get("success"):
            result["message"] = serialize_message(result["message"])

        return result

    except Exception:
        logger.exception("Failed to update message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update message",
        }


async def delete_message(
    database,
    current_user: dict,
    conversation_id: str,
    message_id: str,
):
    try:
        conversation_object_id = convert_object_id(conversation_id)
        message_object_id = convert_object_id(message_id)

        if conversation_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid conversation ID",
            }

        if message_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid message ID",
            }

        result = await message_operations.delete_message(
            database=database,
            message_id=message_object_id,
            conversation_id=conversation_object_id,
            user_id=current_user["_id"],
        )

        return result

    except Exception:
        logger.exception("Failed to delete message")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete message",
        }


async def delete_conversation_messages(
    database,
    current_user: dict,
    conversation_id: str,
):
    try:
        conversation_object_id = convert_object_id(conversation_id)

        if conversation_object_id is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "Invalid conversation ID",
            }

        result = await message_operations.delete_conversation_messages(
            database=database,
            conversation_id=conversation_object_id,
            user_id=current_user["_id"],
        )

        return result

    except Exception:
        logger.exception("Failed to delete conversation messages")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete conversation messages",
        }


async def delete_user_messages(
    database,
    current_user: dict,
):
    try:
        result = await message_operations.delete_user_messages(
            database=database,
            user_id=current_user["_id"],
        )

        return result

    except Exception:
        logger.exception("Failed to delete user messages")
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete user messages",
        }
