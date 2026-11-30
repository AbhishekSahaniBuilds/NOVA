import logging
from typing import Any

from bson import ObjectId

from app.models.prompt import ToolApproval
from app.services.ai import ai_coordinator
from app.services.user_context_service import (
    get_user_context,
    extract_user_context,
    process_context_update,
)
from app.tools.tool_registry import validate_tool_calls

logger = logging.getLogger(__name__)

MAX_MESSAGE_HISTORY = 150
CONTEXT_MESSAGE_HISTORY = 40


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
                logger.warning("Rejected invalid approved tool call: %s", validation_error)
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

            history.append({
                "role": role,
                "content": message_content,
            })

        messages = [
            *history,
            {"role": "user", "content": content.strip()},
        ]

        user_context = {}
        if database is not None and isinstance(user_id, ObjectId):
            context_result = await get_user_context(database, user_id)
            if context_result.get("success"):
                user_context = context_result.get("user_context", {})
            else:
                logger.warning(
                    "Could not retrieve user context: %s",
                    context_result.get("error"),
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

        if (
            database is not None
            and isinstance(user_id, ObjectId)
            and secondary_ai_client is not None
            and not response.get("approval_required")
        ):
            context_messages = [
                *messages[-CONTEXT_MESSAGE_HISTORY:],
                {
                    "role": "assistant",
                    "content": str(response.get("content", "")),
                },
            ]

            extraction_result = await extract_user_context(
                messages=context_messages,
                extractor=lambda items: ai_coordinator.generate_secondary_ai_context(
                    client=secondary_ai_client,
                    messages=items,
                ),
            )

            if extraction_result.get("success"):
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
            else:
                logger.warning(
                    "User context extraction skipped: %s",
                    extraction_result.get("error"),
                )

        return response

    except Exception:
        logger.exception("Chat processing failed.")
        return {
            "provider": "groq",
            "success": False,
            "error": "NOVA encountered an error while processing your message.",
        }
