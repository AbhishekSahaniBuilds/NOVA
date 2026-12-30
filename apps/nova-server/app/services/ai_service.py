from collections.abc import AsyncIterator
from typing import Any

from app.integrations.ai.providers import google, groq


class AIRequestTooLargeError(RuntimeError):
    """Raised when an AI provider rejects a request for exceeding limits."""


class AIService:
    """Normalize existing primary and secondary AI function names."""

    async def primary_generate(
        self,
        client: Any,
        messages: list[dict[str, Any]],
        system_prompt: str,
        tools: list[dict[str, Any]] | None = None,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        return await groq.groq_generate_response(
            client=client,
            messages=messages,
            system_prompt=system_prompt,
            tools=tools,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def primary_stream(
        self,
        client: Any,
        messages: list[dict[str, Any]],
        system_prompt: str,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        try:
            async for token in groq.groq_stream_response(
                client=client,
                messages=messages,
                system_prompt=system_prompt,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
            ):
                yield token
        except groq.GroqRequestTooLargeError as error:
            raise AIRequestTooLargeError(str(error)) from error

    async def secondary_generate(
        self,
        client: Any,
        messages: list[dict[str, Any]],
        system_prompt: str,
        model: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> dict[str, Any]:
        return await google.gemini_generate_response(
            client=client,
            messages=messages,
            system_prompt=system_prompt,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )
