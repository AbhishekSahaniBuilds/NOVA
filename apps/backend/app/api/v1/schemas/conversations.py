from pydantic import BaseModel, Field


class CreateConversationSchema(BaseModel):
    title: str = Field(default="New Conversation", min_length=1, max_length=100)


class UpdateConversationSchema(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    is_archived: bool | None = None
