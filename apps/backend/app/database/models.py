from datetime import datetime, timezone
from typing import Any, Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class DatabaseModel(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)


class UserDatabaseModel(DatabaseModel):
    id: ObjectId = Field(default_factory=ObjectId, alias="_id")
    username: str
    password_hash: str
    token_version: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ConversationsDatabaseModel(DatabaseModel):
    id: ObjectId = Field(default_factory=ObjectId, alias="_id")
    user_id: ObjectId
    title: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_archived: bool = False


class MessagesDatabaseModel(DatabaseModel):
    id: ObjectId = Field(default_factory=ObjectId, alias="_id")
    conversation_id: ObjectId
    user_id: ObjectId
    role: Literal["user", "assistant", "system"]
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserContext(BaseModel):
    communication: dict[str, Any] = Field(default_factory=dict)
    interests: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    goals: list[str] = Field(default_factory=list)
    memories: list[str] = Field(default_factory=list)
    other_context: list[str] = Field(default_factory=list)


class UserContextDatabaseModel(DatabaseModel):
    id: ObjectId = Field(default_factory=ObjectId, alias="_id")
    user_id: ObjectId
    context: UserContext = Field(default_factory=UserContext)
