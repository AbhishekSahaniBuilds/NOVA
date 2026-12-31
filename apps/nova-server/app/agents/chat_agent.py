import logging
from collections.abc import AsyncIterator
from typing import Any

from bson import ObjectId

from app.database.models import UserSettings
from app.database.user_settings_operations import get_user_settings
from app.models.prompt import ToolApproval
from app.api.v1.schemas.messages import CreateMessageSchema
from app.services import strip_provider_metadata
from app.agents import ai_coordinator
from app.services import conversation_service, message_service
from app.services.user_context_service import (
    extract_user_context,
    get_user_context,
    process_context_update,
)
from app.tools.tool_registry import validate_tool_calls

logger = logging.getLogger(__name__)

MAX_MESSAGE_HISTORY = 150
CONTEXT_MESSAGE_HISTORY = 40


def _normalize_history(
    message_history: list[Any] | None,
) -> list[dict[str, str]]:
    history = []

    for message in (message_history or [])[-MAX_MESSAGE_HISTORY:]:
        if hasattr(message, "model_dump"):
            message = message.model_dump()

        if not isinstance(message, dict):
            continue

        role = message.get("role")
        message_content = message.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(message_content, str) or not message_content.strip():
            continue

        history.append(
            {
                "role": role,
                "content": message_content,
            }
        )

    return history


async def _load_personalization_enabled(
    database: Any,
    user_id: ObjectId | None,
) -> bool:
    if database is None or not isinstance(user_id, ObjectId):
        return False

    try:
        settings_result = await get_user_settings(database, user_id)

        if not settings_result.get("success"):
            return False

        settings_document = settings_result.get("user_settings")

        if not isinstance(settings_document, dict):
            return False

        settings = UserSettings.model_validate(settings_document.get("settings") or {})

        return settings.privacy.personalization

    except Exception:
        return False


async def _load_user_context(
    database: Any,
    user_id: ObjectId | None,
    personalization_enabled: bool,
) -> dict[str, Any]:
    if (
        not personalization_enabled
        or database is None
        or not isinstance(user_id, ObjectId)
    ):
        return {}

    context_result = await get_user_context(database, user_id)

    if context_result.get("success"):
        return context_result.get("user_context", {})

    return {}


async def _update_secondary_context(
    database: Any,
    user_id: ObjectId | None,
    secondary_ai_client: Any,
    messages: list[dict[str, Any]],
    personalization_enabled: bool,
) -> None:
    if (
        not personalization_enabled
        or database is None
        or not isinstance(user_id, ObjectId)
        or secondary_ai_client is None
    ):
        return

    try:
        current_result = await get_user_context(database, user_id)
        if not current_result.get("success"):
            logger.warning("Could not load existing context; skipping SecondaryAI update.")
            return

        existing_context = current_result.get("user_context", {})
        extraction_result = await extract_user_context(
            messages=messages[-CONTEXT_MESSAGE_HISTORY:],
            existing_context=existing_context,
            extractor=lambda items, context: ai_coordinator.generate_secondary_ai_context(
                client=secondary_ai_client,
                messages=items,
                existing_context=context,
            ),
        )

        if not extraction_result.get("success"):
            logger.warning(
                "SecondaryAI context extraction failed; preserving existing user context."
            )
            return

        save_result = await process_context_update(
            database=database,
            user_id=user_id,
            proposed_update=extraction_result["context_update"],
        )

        if not save_result.get("success"):
            logger.warning("SecondaryAI context update was rejected; existing context preserved.")

    except Exception:
        logger.exception("SecondaryAI context update failed; preserving existing user context.")


async def stream_chat(
    main_ai_client: Any,
    content: str,
    message_history: list[Any] | None = None,
    database: Any = None,
    user_id: ObjectId | None = None,
    secondary_ai_client: Any = None,
) -> AsyncIterator[str]:
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content cannot be empty.")

    history = _normalize_history(message_history)

    messages = [
        *history,
        {
            "role": "user",
            "content": content.strip(),
        },
    ]

    personalization_enabled = await _load_personalization_enabled(
        database=database,
        user_id=user_id,
    )

    user_context = await _load_user_context(
        database=database,
        user_id=user_id,
        personalization_enabled=personalization_enabled,
    )

    generated_content = ""

    try:
        async for token in ai_coordinator.stream_main_ai_chat_response(
            client=main_ai_client,
            messages=messages,
            user_context=user_context,
        ):
            if not isinstance(token, str) or not token:
                continue

            generated_content += token
            yield token

    except Exception:
        logger.exception("Chat streaming failed.")
        raise

    if not generated_content.strip():
        raise RuntimeError("Groq returned an empty response.")

    context_messages = [
        *messages[-CONTEXT_MESSAGE_HISTORY:],
        {
            "role": "assistant",
            "content": generated_content,
        },
    ]

    await _update_secondary_context(
        database=database,
        user_id=user_id,
        secondary_ai_client=secondary_ai_client,
        messages=context_messages,
        personalization_enabled=personalization_enabled,
    )


async def rename_message(
    main_ai_client: Any,
    conversation_id: str,
    message_id: str,
    content: str,
    database: Any,
    current_user: dict,
    secondary_ai_client: Any = None,
) -> dict[str, Any]:
    if not isinstance(content, str) or not content.strip():
        return {
            "success": False,
            "error": "Message content cannot be empty.",
        }

    conversation_result = await conversation_service.get_conversation(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
    )
    if not conversation_result.get("success"):
        return {
            "success": False,
            "error": conversation_result.get("error", "Conversation does not exist"),
        }

    target_result = await message_service.get_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )
    if not target_result.get("success"):
        return {
            "success": False,
            "error": target_result.get("error", "Message does not exist"),
        }

    target = target_result.get("message")
    if not isinstance(target, dict) or target.get("role") != "user":
        return {
            "success": False,
            "error": "Only user-authored messages can be renamed.",
        }

    history = []
    skip = 0
    page_size = 100

    while True:
        history_result = await message_service.get_conversation_messages(
            database=database,
            conversation_id=conversation_id,
            current_user=current_user,
            skip=skip,
            limit=page_size,
        )
        if not history_result.get("success"):
            return {
                "success": False,
                "error": history_result.get("error", "Unable to retrieve messages."),
            }

        page = history_result.get("messages", [])
        history.extend(page)

        if len(page) < page_size:
            break
        skip += page_size

    target_index = next(
        (
            index
            for index, item in enumerate(history)
            if item.get("_id") == message_id
        ),
        None,
    )
    if target_index is None:
        return {
            "success": False,
            "error": "Message does not exist",
        }

    earlier_history = history[:target_index]
    messages_to_delete = history[target_index:]

    for item in messages_to_delete:
        delete_result = await message_service.delete_message(
            database=database,
            current_user=current_user,
            conversation_id=conversation_id,
            message_id=item["_id"],
        )
        if not delete_result.get("success"):
            return {
                "success": False,
                "error": delete_result.get("error", "Unable to delete messages."),
            }

    ai_response = await process_chat(
        main_ai_client=main_ai_client,
        secondary_ai_client=secondary_ai_client,
        database=database,
        user_id=current_user["_id"],
        content=content.strip(),
        message_history=earlier_history,
        control_mode=False,
    )
    if not ai_response.get("success"):
        return {
            "success": False,
            "error": ai_response.get("error", "Unable to regenerate NOVA's response."),
        }

    user_message = await message_service.create_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_data=CreateMessageSchema(
            role="user",
            content=content.strip(),
        ),
    )
    if not user_message.get("success"):
        return {
            "success": False,
            "error": "Unable to save the renamed message.",
        }

    assistant_content = ai_response.get("content")
    if not isinstance(assistant_content, str) or not assistant_content.strip():
        return {
            "success": False,
            "error": "NOVA generated an empty response.",
        }

    assistant_message = await message_service.create_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_data=CreateMessageSchema(
            role="assistant",
            content=assistant_content,
        ),
    )
    if not assistant_message.get("success"):
        return {
            "success": False,
            "error": "Response generated, but unable to save it.",
        }

    await conversation_service.update_conversation_timestamp(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
    )

    updated_history_result = await message_service.get_conversation_messages(
        database=database,
        conversation_id=conversation_id,
        current_user=current_user,
        skip=0,
        limit=100,
    )
    if not updated_history_result.get("success"):
        return {
            "success": False,
            "error": "The renamed conversation could not be retrieved.",
        }

    return {
        "success": True,
        "message": {
            "_id": user_message.get("message_id"),
            "role": "user",
            "content": content.strip(),
        },
        "assistant": {
            "_id": assistant_message.get("message_id"),
            "role": "assistant",
            "content": assistant_content,
        },
        "messages": updated_history_result.get("messages", []),
    }


async def process_chat(
    main_ai_client: Any,
    content: str,
    message_history: list[Any] | None = None,
    control_mode: bool = False,
    tool_approval: ToolApproval | None = None,
    database: Any = None,
    user_id: ObjectId | None = None,
    secondary_ai_client: Any = None,
) -> dict[str, Any]:
    try:
        if not isinstance(content, str) or not content.strip():
            return {
                "success": False,
                "error": "Message content cannot be empty.",
            }

        if tool_approval is not None:
            if not control_mode:
                return {
                    "success": False,
                    "error": "Tool approval is only available in control mode.",
                }

            requested_calls = [call.model_dump() for call in tool_approval.tool_calls]

            approved_calls, _validation_error = validate_tool_calls(requested_calls)

            if approved_calls is None:
                return {
                    "success": False,
                    "error": "The approved action is invalid.",
                }

            if tool_approval.decision == "denied":
                return {
                    "success": True,
                    "content": "Understood. I won't do that.",
                    "tool_calls": [],
                    "pending_tool_calls": [],
                    "approval_required": False,
                }

            return {
                "success": True,
                "content": ai_coordinator.build_approved_action_message(approved_calls),
                "tool_calls": approved_calls,
                "pending_tool_calls": [],
                "approval_required": False,
            }

        history = _normalize_history(message_history)

        messages = [
            *history,
            {
                "role": "user",
                "content": content.strip(),
            },
        ]

        personalization_enabled = await _load_personalization_enabled(
            database=database,
            user_id=user_id,
        )

        user_context = await _load_user_context(
            database=database,
            user_id=user_id,
            personalization_enabled=personalization_enabled,
        )

        response = await ai_coordinator.generate_master_response(
            main_ai_client=main_ai_client,
            messages=messages,
            control_mode=control_mode,
            user_context=user_context,
        )

        if not isinstance(response, dict):
            raise TypeError("AI coordinator returned an invalid response.")

        if not response.get("success"):
            return strip_provider_metadata(response)

        response.setdefault("pending_tool_calls", [])
        response.setdefault("approval_required", False)

        if personalization_enabled and not response.get("approval_required"):
            context_messages = [
                *messages[-CONTEXT_MESSAGE_HISTORY:],
                {
                    "role": "assistant",
                    "content": str(response.get("content", "")),
                },
            ]

            await _update_secondary_context(
                database=database,
                user_id=user_id,
                secondary_ai_client=secondary_ai_client,
                messages=context_messages,
                personalization_enabled=personalization_enabled,
            )

        return strip_provider_metadata(response)

    except Exception:
        logger.exception("Chat processing failed.")

        return {
            "success": False,
            "error": "NOVA encountered an error while processing your message.",
        }
