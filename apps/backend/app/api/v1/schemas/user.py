from pydantic import BaseModel, Field


class UpdateUserSchema(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=32)
    current_password: str | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=128)
