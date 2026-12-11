from pymongo.asynchronous.database import AsyncDatabase


def get_users_collection(database: AsyncDatabase):
    return database["users"]


def get_conversations_collection(database: AsyncDatabase):
    return database["conversations"]


def get_messages_collection(database: AsyncDatabase):
    return database["messages"]


def get_user_context_collection(database: AsyncDatabase):
    return database["user_context"]


def get_user_settings_collection(database: AsyncDatabase):
    return database["user_settings"]
