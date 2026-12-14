from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.main_ai_response import ToolCall


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"] = Field(
        description="Speaker role in the chat history.",
    )
    content: str = Field(
        min_length=1,
        max_length=12000,
    )

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content cannot be blank.")
        return value


class ToolApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "denied"] = Field(
        description="Whether the proposed tool calls may execute.",
    )
    tool_calls: list[ToolCall] = Field(
        min_length=1,
        description="Tool calls awaiting approval.",
    )


class UserPrompt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str = Field(
        min_length=1,
        description="ID of the conversation receiving this prompt.",
        examples=["507f1f77bcf86cd799439011"],
    )
    content: str = Field(
        min_length=1,
        max_length=12000,
    )

    control_mode: bool = Field(
        default=False,
        description="Enable tool-oriented control mode.",
    )

    tool_approval: ToolApproval | None = None

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content cannot be blank.")
        return value
