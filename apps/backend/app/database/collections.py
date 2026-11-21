from pymongo.asynchronous.database import AsyncDatabase


def get_users_collection(database: AsyncDatabase):
    return database["users"]


def get_conversations_collection(database: AsyncDatabase):
    return database["conversations"]


def get_messages_collection(database: AsyncDatabase):
    return database["messages"]
