from pydantic import BaseModel, ConfigDict, Field


class CreateConversationSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        default="New Conversation",
        min_length=1,
        max_length=100,
        description="Display title for the conversation.",
        examples=["Project planning"],
    )


class UpdateConversationSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="New conversation title.",
    )
    is_archived: bool | None = Field(
        default=None,
        description="Whether the conversation is archived.",
    )
