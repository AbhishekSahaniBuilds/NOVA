from pydantic import BaseModel, ConfigDict, Field

from app.api.v1.schemas.common import CurrentPassword, Password


class UpdateUserSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=32,
        description="New unique username.",
    )
    current_password: CurrentPassword | None = Field(
        default=None,
        description="Existing password; required when changing passwords.",
    )
    new_password: Password | None = Field(
        default=None,
        description="New password; required together with current_password.",
    )


class DeleteUserSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: CurrentPassword = Field(
        description="Existing password; required to delete the account.",
    )
