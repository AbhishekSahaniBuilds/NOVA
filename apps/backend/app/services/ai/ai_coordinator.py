import json
import logging
import math
from collections.abc import AsyncIterator
from typing import Any

from pydantic import ValidationError

from app.core.config import settings
from app.database.models import UserContext
from app.models import MainAIResponse
from app.prompts import chat_prompt, control_prompt
from app.prompts.secondary_ai_prompt import CONTEXT_EXTRACTION_PROMPT
from app.services.ai import google_service, groq_service
from app.tools.tool_registry import get_available_tools, validate_tool_calls

logger = logging.getLogger(__name__)

GROQ_TPM_LIMIT = 8000
CHAT_OUTPUT_TOKEN_BUDGET = 1536
CHAT_REQUEST_SAFETY_MARGIN = 512
CHAT_INPUT_TOKEN_BUDGET = (
    GROQ_TPM_LIMIT - CHAT_OUTPUT_TOKEN_BUDGET - CHAT_REQUEST_SAFETY_MARGIN
)

TOKEN_ESTIMATE_CHARACTERS_PER_TOKEN = 3


def _context_model_defaults() -> dict[str, Any]:
    return UserContext().model_dump()


def _serialize_for_token_estimation(value: Any) -> str:
    if isinstance(value, str):
        return value

    return json.dumps(
        value,
        ensure_ascii=False,
        default=str,
    )


def _estimate_text_tokens(value: Any) -> int:
    if value is None:
        return 0

    text = _serialize_for_token_estimation(value)
    if not text:
        return 0

    byte_length = len(text.encode("utf-8"))
    return math.ceil(byte_length / TOKEN_ESTIMATE_CHARACTERS_PER_TOKEN)


def _estimate_message_tokens(message: dict[str, Any]) -> int:
    return 8 + _estimate_text_tokens(message)


def _estimate_chat_input_tokens(
    messages: list[dict[str, Any]],
    system_prompt: str,
) -> int:
    total = _estimate_text_tokens(system_prompt)

    for message in messages:
        total += _estimate_message_tokens(message)

    return total


def _fit_chat_messages(
    messages: list[dict[str, Any]],
    system_prompt: str,
) -> list[dict[str, Any]]:
    if not messages:
        raise ValueError("No chat messages were provided.")

    latest_user_index = None

    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]

        if isinstance(message, dict) and message.get("role") == "user":
            latest_user_index = index
            break

    if latest_user_index is None:
        raise ValueError("No valid user message was found.")

    latest_user_message = messages[latest_user_index]

    system_tokens = _estimate_text_tokens(system_prompt)
    latest_user_tokens = _estimate_message_tokens(latest_user_message)
    minimum_required = system_tokens + latest_user_tokens

    logger.info(
        (
            "Chat token estimate before history trimming: "
            "system=%s, latest_user=%s, input_budget=%s, "
            "system_chars=%s, latest_user_chars=%s."
        ),
        system_tokens,
        latest_user_tokens,
        CHAT_INPUT_TOKEN_BUDGET,
        len(system_prompt),
        len(_serialize_for_token_estimation(latest_user_message)),
    )

    if minimum_required > CHAT_INPUT_TOKEN_BUDGET:
        raise ValueError(
            "The system prompt and latest user message exceed the available "
            "Groq input budget. Check the user-context size and latest message "
            "size. The request was stopped before calling Groq."
        )

    selected_messages = [latest_user_message]
    used_tokens = minimum_required
    dropped_messages = len(messages) - 1

    for index in range(latest_user_index - 1, -1, -1):
        message = messages[index]

        if not isinstance(message, dict):
            dropped_messages -= 1
            continue

        message_tokens = _estimate_message_tokens(message)

        if used_tokens + message_tokens > CHAT_INPUT_TOKEN_BUDGET:
            break

        selected_messages.append(message)
        used_tokens += message_tokens
        dropped_messages -= 1

    selected_messages.reverse()

    logger.info(
        (
            "Chat context prepared. Estimated input tokens: %s/%s. "
            "Retained messages: %s. Dropped messages: %s."
        ),
        used_tokens,
        CHAT_INPUT_TOKEN_BUDGET,
        len(selected_messages),
        max(dropped_messages, 0),
    )

    return selected_messages


def _describe_tool_action(tool_call: dict[str, Any]) -> str:
    name = tool_call["name"]
    arguments = tool_call["arguments"]

    if name == "open_application":
        return f"open {arguments['application']}"
    if name == "open_file":
        return f"open the file {arguments['file_path']}"
    if name == "open_folder":
        return f"open the folder {arguments['folder_path']}"
    return "perform the requested action"


def _join_tool_actions(actions: list[str]) -> str:
    if len(actions) < 3:
        return " and ".join(actions)
    return f"{', '.join(actions[:-1])}, and {actions[-1]}"


def build_tool_approval_question(
    tool_calls: list[dict[str, Any]],
) -> str:
    actions = [_describe_tool_action(call) for call in tool_calls]

    if len(actions) == 1:
        return f"I can {actions[0]}. Would you like me to?"

    return f"I can {_join_tool_actions(actions)}. Would you like me to do that?"


def build_approved_action_message(
    tool_calls: list[dict[str, Any]],
) -> str:
    actions = [_describe_tool_action(call) for call in tool_calls]
    return f"Okay, I'll {_join_tool_actions(actions)}."


async def generate_master_response(
    main_ai_client: Any,
    messages: list[dict[str, Any]],
    control_mode: bool = False,
    user_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not messages:
        return {
            "provider": "groq",
            "success": False,
            "error": "No messages were provided.",
        }

    if not get_latest_user_message(messages):
        return {
            "provider": "groq",
            "success": False,
            "error": "No valid user message was found.",
        }

    result = await generate_main_ai_response(
        client=main_ai_client,
        messages=messages,
        control_mode=control_mode,
        user_context=user_context,
    )

    if not result.get("success"):
        return result

    native_tool_calls = result.get("tool_calls") or []

    if native_tool_calls:
        if not control_mode:
            logger.warning("Rejected an unexpected native tool call in chat mode.")
            return {
                "provider": result.get("provider", "groq"),
                "success": False,
                "error": "Groq returned an unexpected tool call.",
            }

        validated_calls, validation_error = validate_tool_calls(native_tool_calls)

        if validated_calls is None:
            logger.warning(
                "Rejected invalid native tool call: %s",
                validation_error,
            )
            return {
                "provider": result.get("provider", "groq"),
                "success": False,
                "error": "Groq returned an invalid tool call.",
            }

        return {
            **result,
            "success": True,
            "content": build_tool_approval_question(validated_calls),
            "tool_calls": [],
            "pending_tool_calls": validated_calls,
            "approval_required": True,
        }

    main_data, _ = validate_main_ai_response(result.get("content"))

    if main_data is None and control_mode:
        content = result.get("content")

        if isinstance(content, str) and content.strip():
            return {
                **result,
                "success": True,
                "content": content,
                "tool_calls": [],
            }

    if main_data is None:
        logger.warning("Groq returned invalid structured response.")
        return {
            "provider": "groq",
            "success": False,
            "error": "Groq returned an invalid structured response.",
        }

    structured_tool_calls = [call.model_dump() for call in main_data.tool_calls]

    if structured_tool_calls:
        logger.warning("Rejected structured tool calls; native calls are required.")
        return {
            "provider": "groq",
            "success": False,
            "error": (
                "Groq returned an unexpected tool call."
                if not control_mode
                else "Groq returned a non-native tool call."
            ),
        }

    if not main_data.content.strip():
        return {
            "provider": "groq",
            "success": False,
            "error": "Groq returned an empty structured response.",
        }

    return {
        **result,
        "success": True,
        "content": main_data.content,
        "tool_calls": [],
    }


async def generate_main_ai_response(
    client: Any,
    messages: list[dict[str, Any]],
    control_mode: bool = False,
    user_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if control_mode:
        return await generate_main_ai_control_response(
            client=client,
            messages=messages,
            user_context=user_context,
        )

    return await generate_main_ai_chat_response(
        client=client,
        messages=messages,
        user_context=user_context,
    )


async def generate_main_ai_chat_response(
    client: Any,
    messages: list[dict[str, Any]],
    user_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    system_prompt = chat_prompt.build_chat_prompt(user_context or {})

    try:
        fitted_messages = _fit_chat_messages(
            messages=messages,
            system_prompt=system_prompt,
        )
    except ValueError as error:
        return {
            "provider": "groq",
            "success": False,
            "error": str(error),
        }

    return await generate_groq_response(
        client=client,
        messages=fitted_messages,
        system_prompt=system_prompt,
        control_mode=False,
        temperature=0.7,
        max_tokens=CHAT_OUTPUT_TOKEN_BUDGET,
        tools=None,
    )


async def generate_main_ai_control_response(
    client: Any,
    messages: list[dict[str, Any]],
    user_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return await generate_groq_response(
        client=client,
        messages=messages,
        system_prompt=control_prompt.build_control_prompt(user_context or {}),
        control_mode=True,
        temperature=0.2,
        max_tokens=4096,
        tools=get_available_tools(),
    )


async def generate_groq_response(
    client: Any,
    messages: list[dict[str, Any]],
    system_prompt: str,
    tools: list[dict[str, Any]] | None = None,
    control_mode: bool = False,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> dict[str, Any]:
    if client is None:
        return {
            "provider": "groq",
            "success": False,
            "error": "Groq client is not available.",
        }

    primary_model = settings.groq_model_primary
    fallback_model = settings.groq_model_fallback
    selected_tools = tools

    if control_mode and selected_tools is None:
        selected_tools = get_available_tools()

    if not control_mode:
        selected_tools = None

    primary_result = await groq_service.groq_generate_response(
        client=client,
        messages=messages,
        system_prompt=system_prompt,
        tools=selected_tools,
        model=primary_model,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    if primary_result.get("success"):
        return primary_result

    if primary_result.get("error_code") == "request_too_large":
        return primary_result

    if not fallback_model or fallback_model == primary_model:
        return primary_result

    fallback_result = await groq_service.groq_generate_response(
        client=client,
        messages=messages,
        system_prompt=system_prompt,
        tools=selected_tools,
        model=fallback_model,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    if fallback_result.get("success"):
        fallback_result["used_fallback"] = True

    return fallback_result


async def stream_main_ai_chat_response(
    client: Any,
    messages: list[dict[str, Any]],
    user_context: dict[str, Any] | None = None,
) -> AsyncIterator[str]:
    if client is None:
        raise RuntimeError("Groq client is not available.")

    primary_model = settings.groq_model_primary
    fallback_model = settings.groq_model_fallback

    if not primary_model:
        raise RuntimeError("No primary Groq model was configured.")

    system_prompt = chat_prompt.build_streaming_chat_prompt(user_context or {})

    fitted_messages = _fit_chat_messages(
        messages=messages,
        system_prompt=system_prompt,
    )

    started = False

    try:
        async for token in groq_service.groq_stream_response(
            client=client,
            messages=fitted_messages,
            system_prompt=system_prompt,
            model=primary_model,
            temperature=0.7,
            max_tokens=CHAT_OUTPUT_TOKEN_BUDGET,
        ):
            if token:
                started = True
                yield token

        return

    except groq_service.GroqRequestTooLargeError:
        logger.exception(
            "Groq rejected the chat request because it exceeded the TPM limit."
        )
        raise RuntimeError(
            "Groq rejected this request because it exceeds the available token "
            "limit. Try a shorter message or a new conversation."
        ) from None

    except Exception:
        if started:
            raise

        logger.exception("Primary Groq streaming failed before producing content.")

    if not fallback_model or fallback_model == primary_model:
        raise RuntimeError("Groq streaming generation failed.")

    try:
        async for token in groq_service.groq_stream_response(
            client=client,
            messages=fitted_messages,
            system_prompt=system_prompt,
            model=fallback_model,
            temperature=0.7,
            max_tokens=CHAT_OUTPUT_TOKEN_BUDGET,
        ):
            if token:
                yield token

    except groq_service.GroqRequestTooLargeError:
        logger.exception(
            "Fallback Groq model also rejected the oversized chat request."
        )
        raise RuntimeError(
            "Both Groq models rejected this request because it exceeds the "
            "available token limit. Try a shorter message or a new conversation."
        ) from None

    except Exception:
        logger.exception("Fallback Groq streaming failed.")
        raise RuntimeError("Groq streaming generation failed.") from None


async def generate_secondary_ai_context(
    client: Any,
    messages: list[dict[str, Any]],
) -> dict[str, Any]:
    if client is None:
        raise RuntimeError("Gemini client is not available.")

    defaults = _context_model_defaults()
    schema = json.dumps(defaults, ensure_ascii=False, indent=2)
    conversation = json.dumps(messages, ensure_ascii=False, default=str)

    model = (
        getattr(settings, "gemini_model_secondary", None)
        or getattr(settings, "gemini_model", None)
        or "gemini-3.5-flash-lite"
    )

    result = await google_service.gemini_generate_response(
        client=client,
        messages=[
            {
                "role": "user",
                "content": (
                    "Context schema and default values:\n"
                    f"{schema}\n\n"
                    "Conversation to analyze:\n"
                    f"{conversation}\n\n"
                    "Extract the supported user context now."
                ),
            }
        ],
        system_prompt=CONTEXT_EXTRACTION_PROMPT,
        model=model,
        temperature=0.1,
        max_tokens=2048,
    )

    if not result.get("success"):
        raise RuntimeError(
            result.get("error", "SecondaryAI context extraction failed.")
        )

    content = result.get("content")

    if isinstance(content, dict):
        extracted = content
    elif isinstance(content, str):
        extracted = json.loads(content)
    else:
        raise ValueError("SecondaryAI returned an invalid context response.")

    if not isinstance(extracted, dict):
        raise ValueError("SecondaryAI context response must be a JSON object.")

    return extracted


def parse_ai_content(content: Any) -> dict[str, Any] | None:
    if isinstance(content, dict):
        return content

    if not isinstance(content, str):
        return None

    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return None

    return parsed if isinstance(parsed, dict) else None


def validate_main_ai_response(
    content: Any,
) -> tuple[MainAIResponse | None, str | None]:
    parsed = parse_ai_content(content)

    if parsed is None:
        return None, "Groq content is not a valid JSON object."

    try:
        return MainAIResponse.model_validate(parsed), None
    except ValidationError as error:
        return None, str(error)


def get_latest_user_message(messages: list[dict[str, Any]]) -> str:
    for message in reversed(messages):
        if isinstance(message, dict) and message.get("role") == "user":
            content = message.get("content")

            if isinstance(content, str):
                return content

    return ""
