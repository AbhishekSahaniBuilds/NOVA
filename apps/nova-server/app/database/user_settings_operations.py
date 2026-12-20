import logging

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database.collections import get_user_settings_collection
from app.database.models import (
    UserSettings,
    UserSettingsDatabaseModel,
)

logger = logging.getLogger(__name__)


def _flatten_settings(data: dict, prefix: str = "settings") -> dict:
    flattened = {}

    for key, value in data.items():
        field = f"{prefix}.{key}"

        if isinstance(value, dict) and value:
            flattened.update(_flatten_settings(value, field))
        else:
            flattened[field] = value

    return flattened


async def create_user_settings(
    database,
    settings: UserSettingsDatabaseModel,
    session=None,
):
    try:
        settings_document = settings.model_dump(by_alias=True)

        result = await get_user_settings_collection(database).insert_one(
            settings_document,
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "user_id": settings.user_id,
            "user_settings_id": result.inserted_id,
        }

    except DuplicateKeyError:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "User settings already exist.",
        }

    except Exception:
        logger.exception("Failed to create user settings.")

        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to create user settings.",
        }


async def get_user_settings(
    database,
    user_id: ObjectId,
    session=None,
):
    try:
        settings = UserSettingsDatabaseModel(user_id=user_id)
        settings_document = settings.model_dump(by_alias=True)

        user_settings = await get_user_settings_collection(
            database
        ).find_one_and_update(
            {"user_id": user_id},
            {"$setOnInsert": settings_document},
            upsert=True,
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "user_settings": user_settings,
        }

    except DuplicateKeyError:
        user_settings = await get_user_settings_collection(database).find_one(
            {"user_id": user_id},
            session=session,
        )

        if user_settings is not None:
            return {
                "provider": "mongodb",
                "success": True,
                "user_settings": user_settings,
            }

        logger.exception("Duplicate settings creation could not be resolved.")

        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve user settings.",
        }

    except Exception:
        logger.exception("Failed to retrieve user settings.")

        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to retrieve user settings.",
        }


async def update_user_settings(
    database,
    user_id: ObjectId,
    new_settings: UserSettings,
    session=None,
):
    try:
        settings_data = new_settings.model_dump(
            mode="python",
            exclude_unset=True,
        )

        if not settings_data:
            return await get_user_settings(
                database,
                user_id,
                session=session,
            )

        update_data = _flatten_settings(settings_data)

        user_settings = await get_user_settings_collection(
            database
        ).find_one_and_update(
            {"user_id": user_id},
            {"$set": update_data},
            return_document=ReturnDocument.AFTER,
            session=session,
        )

        if user_settings is None:
            return {
                "provider": "mongodb",
                "success": False,
                "error": "User settings could not be updated.",
            }

        return {
            "provider": "mongodb",
            "success": True,
            "user_settings": user_settings,
        }

    except Exception:
        logger.exception("Failed to update user settings.")

        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to update user settings.",
        }


async def delete_user_settings(
    database,
    user_id: ObjectId,
    session=None,
):
    try:
        user_settings = await get_user_settings_collection(
            database
        ).find_one_and_delete(
            {"user_id": user_id},
            session=session,
        )

        return {
            "provider": "mongodb",
            "success": True,
            "user_settings": user_settings,
        }

    except Exception:
        logger.exception("Failed to delete user settings.")

        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to delete user settings.",
        }
