import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from groq import AsyncGroq

from app.core.config import settings

logger = logging.getLogger(__name__)


class GroqRequestTooLargeError(RuntimeError):
    """Raised when Groq rejects a request for exceeding its token/request limit."""


def _is_request_too_large_error(error: Exception) -> bool:
    status_code = getattr(error, "status_code", None)
    message = str(error).lower()

    if status_code == 413:
        return True

    indicators = (
        "request too large",
        "request_too_large",
        "tokens per minute",
        "token limit for this request",
        "maximum context length",
        "input is too long",
        "prompt is too long",
    )
    return any(indicator in message for indicator in indicators)


async def connect_to_groq() -> dict[str, Any]:
    if not settings.groq_api_key:
        logger.error("GROQ_API_KEY is not configured.")
        return {
            "provider": "groq",
            "success": False,
            "client": None,
            "error": "GROQ_API_KEY is not configured.",
        }

    try:
        client = AsyncGroq(api_key=settings.groq_api_key)
        return {
            "provider": "groq",
            "success": True,
            "client": client,
        }

    except Exception:
        logger.exception("Failed to initialize Groq.")
        return {
            "provider": "groq",
            "success": False,
            "client": None,
            "error": "Groq could not be initialized.",
        }


async def disconnect_to_groq(
    client: AsyncGroq | None,
) -> None:
    if client is None:
        return

    await client.close()


async def groq_generate_response(
    client: AsyncGroq | None,
    messages: list[dict[str, Any]],
    system_prompt: str,
    tools: list[dict[str, Any]] | None = None,
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 2048,
) -> dict[str, Any]:
    if client is None:
        return {
            "provider": "groq",
            "success": False,
            "error": "Groq client is not available.",
        }

    if not model:
        return {
            "provider": "groq",
            "success": False,
            "error": "No Groq model was configured.",
        }

    if not isinstance(messages, list):
        return {
            "provider": "groq",
            "success": False,
            "error": "Messages must be provided as a list.",
        }

    try:
        request_messages = [
            {
                "role": "system",
                "content": system_prompt,
            },
            *messages,
        ]

        request_data: dict[str, Any] = {
            "model": model,
            "messages": request_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if tools:
            request_data["tools"] = tools
            request_data["tool_choice"] = "auto"
        else:
            request_data["response_format"] = {
                "type": "json_object",
            }

        response = await client.chat.completions.create(**request_data)

        if not response.choices:
            raise RuntimeError("Groq returned an empty choices list.")

        message = response.choices[0].message
        tool_calls: list[dict[str, Any]] = []

        if message.tool_calls:
            for tool_call in message.tool_calls:
                function_name = tool_call.function.name
                raw_arguments = tool_call.function.arguments or "{}"

                try:
                    arguments = json.loads(raw_arguments)
                except json.JSONDecodeError as error:
                    raise ValueError(
                        f"Invalid arguments for tool {function_name}."
                    ) from error

                if not isinstance(arguments, dict):
                    raise ValueError("Tool arguments must be a JSON object.")

                tool_calls.append(
                    {
                        "name": function_name,
                        "arguments": arguments,
                    }
                )

        content = message.content or ""

        if not content and not tool_calls:
            raise RuntimeError("Groq returned neither content nor tool calls.")

        return {
            "provider": "groq",
            "model": model,
            "success": True,
            "content": content,
            "tool_calls": tool_calls,
        }

    except Exception as error:
        if _is_request_too_large_error(error):
            logger.warning(
                "Groq rejected an oversized request using model %s: %s",
                model,
                error,
            )
            return {
                "provider": "groq",
                "model": model,
                "success": False,
                "error_code": "request_too_large",
                "error": (
                    "The request exceeds the available Groq token-per-minute "
                    "or request-size limit."
                ),
            }

        logger.exception("Groq generation failed using model %s.", model)
        return {
            "provider": "groq",
            "model": model,
            "success": False,
            "error": "Groq request failed.",
        }


async def groq_stream_response(
    client: AsyncGroq | None,
    messages: list[dict[str, Any]],
    system_prompt: str,
    model: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> AsyncIterator[str]:
    if client is None:
        raise RuntimeError("Groq client is not available.")

    if not model:
        raise RuntimeError("No Groq model was configured.")

    if not isinstance(messages, list):
        raise ValueError("Messages must be provided as a list.")

    request_messages = [
        {
            "role": "system",
            "content": system_prompt,
        },
        *messages,
    ]

    try:
        stream = await client.chat.completions.create(
            model=model,
            messages=request_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )

        async for chunk in stream:
            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)

            if isinstance(content, str) and content:
                yield content

    except Exception as error:
        if _is_request_too_large_error(error):
            logger.warning(
                "Groq rejected an oversized streaming request using model %s: %s",
                model,
                error,
            )
            raise GroqRequestTooLargeError(
                "Groq rejected the request because it exceeded its token/request limit."
            ) from error

        logger.exception(
            "Groq streaming generation failed using model %s.",
            model,
        )
        raise


async def groq_get_model_list(
    client: AsyncGroq | None,
) -> dict[str, Any]:
    if client is None:
        return {
            "provider": "groq",
            "success": False,
            "error": "Groq client is not available.",
        }

    try:
        response = await client.models.list()
        models = [model.id for model in response.data]

        return {
            "provider": "groq",
            "success": True,
            "models": models,
        }

    except Exception:
        logger.exception("Failed to retrieve Groq models.")
        return {
            "provider": "groq",
            "success": False,
            "error": "Unable to retrieve Groq models.",
        }
