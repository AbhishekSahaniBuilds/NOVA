from app.database.indexes import create_database_indexes

COLLECTIONS = ("users", "conversations", "messages", "user_context", "user_settings")


async def setup_database(database):
    existing_collections = await database.list_collection_names()

    for collection_name in COLLECTIONS:
        if collection_name not in existing_collections:
            await database.create_collection(collection_name)

    await create_database_indexes(database)
