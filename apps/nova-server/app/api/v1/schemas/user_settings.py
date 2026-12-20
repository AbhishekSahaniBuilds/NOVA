from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UpdateUserSettingsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    appearance: dict[str, Any] | None = Field(
        default=None,
        description="Appearance preferences, such as theme or density.",
    )
    chat: dict[str, Any] | None = Field(
        default=None,
        description="Chat preferences.",
    )
    notifications: dict[str, Any] | None = Field(
        default=None,
        description="Notification preferences.",
    )
    privacy: dict[str, Any] | None = Field(
        default=None,
        description="Privacy and personalization preferences.",
    )
    accessibility: dict[str, Any] | None = Field(
        default=None,
        description="Accessibility preferences.",
    )
