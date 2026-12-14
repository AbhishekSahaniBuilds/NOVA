from pydantic import BaseModel, ConfigDict, Field


class UpdateUserSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=32,
        description="New unique username.",
    )
    current_password: str | None = Field(
        default=None,
        max_length=128,
        description="Existing password; required when changing passwords.",
    )
    new_password: str | None = Field(
        default=None,
        min_length=8,
        max_length=128,
        description="New password; required together with current_password.",
    )
