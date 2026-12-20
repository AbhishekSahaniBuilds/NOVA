from pymongo import ASCENDING


async def create_database_indexes(database):
    await database.users.create_index(
        [("username", ASCENDING)],
        unique=True,
        name="unique_username",
    )

    await database.user_context.create_index(
        [("user_id", ASCENDING)],
        unique=True,
        name="unique_user_context",
    )
    await database.user_settings.create_index(
        [("user_id", ASCENDING)],
        unique=True,
        name="unique_user_settings",
    )

    await database.conversations.create_index(
        [("user_id", ASCENDING)],
        name="conversations_user_id",
    )

    await database.messages.create_index(
        [
            ("conversation_id", ASCENDING),
            ("created_at", ASCENDING),
        ],
        name="messages_conversation_created_at",
    )

    await database.messages.create_index(
        [("user_id", ASCENDING)],
        name="messages_user_id",
    )
