from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UpdateUserSettingsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    appearance: dict[str, Any] | None = Field(default=None)
    chat: dict[str, Any] | None = Field(default=None)
    notifications: dict[str, Any] | None = Field(default=None)
    privacy: dict[str, Any] | None = Field(default=None)
    accessibility: dict[str, Any] | None = Field(default=None)
