
from bson import ObjectId

from app.api.v1.schemas.conversations import CreateConversationSchema
from app.database import conversation_operations, message_operations
from app.database.models import ConversationsDatabaseModel
from app.services import strip_provider_metadata



def serialize_conversation(conversation: dict) -> dict:
    conversation["_id"] = str(conversation["_id"])
    conversation["user_id"] = str(conversation["user_id"])
    return conversation


def convert_conversation_id(conversation_id: str):
    if not ObjectId.is_valid(conversation_id):
        return None

    return ObjectId(conversation_id)


async def create_conversation(
    database,
    current_user: dict,
    conversation_data: CreateConversationSchema,
):
    try:
        conversation_document = ConversationsDatabaseModel(
            user_id=current_user["_id"],
            title=conversation_data.title,
        )

        result = await conversation_operations.create_conversation(
            database=database,
            conversation_data=conversation_document,
        )

        return strip_provider_metadata(result)

    except Exception:
        return {
            "success": False,
            "error": "Failed to create conversation",
        }


async def get_conversation(
    database,
    current_user: dict,
    conversation_id: str,
):
    try:
        object_id = convert_conversation_id(conversation_id)

        if object_id is None:
            return {
                "success": False,
                "error": "Invalid conversation ID",
            }

        result = await conversation_operations.get_conversation_by_id(
            database=database,
            conversation_id=object_id,
            user_id=current_user["_id"],
        )

        if result.get("success"):
            result["conversation"] = serialize_conversation(result["conversation"])

        return strip_provider_metadata(result)

    except Exception:
        return {
            "success": False,
            "error": "Failed to retrieve conversation",
        }


async def get_user_conversations(
    database,
    current_user: dict,
    skip: int = 0,
    limit: int = 20,
):
    try:
        result = await conversation_operations.get_user_conversations(
            database=database,
            user_id=current_user["_id"],
            skip=skip,
            limit=limit,
        )

        if result.get("success"):
            result["conversations"] = [
                serialize_conversation(conversation)
                for conversation in result["conversations"]
            ]

        return strip_provider_metadata(result)

    except Exception:
        return {
            "success": False,
            "error": "Failed to retrieve conversations",
        }


async def update_conversation(
    database,
    current_user: dict,
    conversation_id: str,
    update_data: dict,
):
    try:
        object_id = convert_conversation_id(conversation_id)

        if object_id is None:
            return {
                "success": False,
                "error": "Invalid conversation ID",
            }

        if not update_data:
            return {
                "success": False,
                "error": "No update data provided",
            }

        result = await conversation_operations.update_conversation(
            database=database,
            conversation_id=object_id,
            user_id=current_user["_id"],
            update_data=update_data,
        )

        if result.get("success"):
            result["conversation"] = serialize_conversation(result["conversation"])

        return strip_provider_metadata(result)

    except Exception:
        return {
            "success": False,
            "error": "Failed to update conversation",
        }


async def update_conversation_timestamp(
    database,
    current_user: dict,
    conversation_id: str,
):
    try:
        object_id = convert_conversation_id(conversation_id)

        if object_id is None:
            return {
                "success": False,
                "error": "Invalid conversation ID",
            }

        return strip_provider_metadata(
            await conversation_operations.update_conversation_timestamp(
                database=database,
                conversation_id=object_id,
                user_id=current_user["_id"],
            )
        )

    except Exception:
        return {
            "success": False,
            "error": "Failed to update conversation timestamp",
        }


async def delete_conversation(
    database,
    current_user: dict,
    conversation_id: str,
):
    try:
        object_id = convert_conversation_id(conversation_id)

        if object_id is None:
            return {
                "success": False,
                "error": "Invalid conversation ID",
            }

        conversation_response = await conversation_operations.get_conversation_by_id(
            database=database,
            conversation_id=object_id,
            user_id=current_user["_id"],
        )

        if not conversation_response.get("success"):
            return strip_provider_metadata(conversation_response)

        message_response = await message_operations.delete_conversation_messages(
            database=database,
            conversation_id=object_id,
            user_id=current_user["_id"],
        )

        if not message_response.get("success"):
            return {
                "success": False,
                "error": "Failed to delete conversation messages",
                "cleanup_error": message_response.get("error"),
            }

        result = await conversation_operations.delete_conversation(
            database=database,
            conversation_id=object_id,
            user_id=current_user["_id"],
        )

        if not result.get("success"):
            return {
                "success": False,
                "error": "Messages were deleted, but conversation deletion failed",
                "deleted_messages": message_response.get("deleted_count", 0),
                "cleanup_error": result.get("error"),
            }

        result["deleted_messages"] = message_response.get("deleted_count", 0)

        return strip_provider_metadata(result)

    except Exception:
        return {
            "success": False,
            "error": "Failed to delete conversation",
        }


async def delete_user_conversations(database, current_user: dict):
    try:
        return strip_provider_metadata(
            await conversation_operations.delete_user_conversations(
                database=database,
                user_id=current_user["_id"],
            )
        )

    except Exception:
        return {
            "success": False,
            "error": "Failed to delete user conversations",
        }
