import logging
from collections.abc import AsyncIterator
from typing import Any

from bson import ObjectId

from app.database.models import UserSettings
from app.database.user_settings_operations import get_user_settings
from app.models.prompt import ToolApproval
from app.services.ai import ai_coordinator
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
            logger.warning(
                "Could not retrieve user settings: %s",
                settings_result.get("error"),
            )
            return False

        settings_document = settings_result.get("user_settings")

        if not isinstance(settings_document, dict):
            return False

        settings = UserSettings.model_validate(settings_document.get("settings") or {})

        return settings.privacy.personalization

    except Exception:
        logger.exception("Failed to load personalization preference.")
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

    logger.warning(
        "Could not retrieve user context: %s",
        context_result.get("error"),
    )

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
        extraction_result = await extract_user_context(
            messages=messages[-CONTEXT_MESSAGE_HISTORY:],
            extractor=lambda items: ai_coordinator.generate_secondary_ai_context(
                client=secondary_ai_client,
                messages=items,
            ),
        )

        if not extraction_result.get("success"):
            logger.warning(
                "SecondaryAI context extraction skipped: %s",
                extraction_result.get("error"),
            )
            return

        save_result = await process_context_update(
            database=database,
            user_id=user_id,
            proposed_context=extraction_result["user_context"],
        )

        if save_result.get("success"):
            logger.info("User context updated for user %s.", user_id)
        else:
            logger.warning(
                "User context persistence failed: %s",
                save_result.get("error"),
            )

    except Exception:
        logger.exception("SecondaryAI context update failed.")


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
                "provider": "groq",
                "success": False,
                "error": "Message content cannot be empty.",
            }

        if tool_approval is not None:
            if not control_mode:
                return {
                    "provider": "groq",
                    "success": False,
                    "error": "Tool approval is only available in control mode.",
                }

            requested_calls = [call.model_dump() for call in tool_approval.tool_calls]

            approved_calls, validation_error = validate_tool_calls(requested_calls)

            if approved_calls is None:
                logger.warning(
                    "Rejected invalid approved tool call: %s",
                    validation_error,
                )
                return {
                    "provider": "groq",
                    "success": False,
                    "error": "The approved action is invalid.",
                }

            if tool_approval.decision == "denied":
                return {
                    "provider": "groq",
                    "success": True,
                    "content": "Understood. I won't do that.",
                    "tool_calls": [],
                    "pending_tool_calls": [],
                    "approval_required": False,
                }

            return {
                "provider": "groq",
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
            return response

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

        return response

    except Exception:
        logger.exception("Chat processing failed.")

        return {
            "provider": "groq",
            "success": False,
            "error": "NOVA encountered an error while processing your message.",
        }
