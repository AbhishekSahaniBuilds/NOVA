import logging
from typing import Any

from bson import ObjectId
from pydantic import ValidationError

from app.database.models import (
    UserSettings,
    UserSettingsDatabaseModel,
)
from app.database.user_settings_operations import (
    get_user_settings as get_user_settings_operation,
)
from app.database.user_settings_operations import (
    update_user_settings as update_user_settings_operation,
)

logger = logging.getLogger(__name__)


async def get_user_settings(
    database: Any,
    user_id: ObjectId,
) -> dict[str, Any]:
    try:
        if not isinstance(user_id, ObjectId):
            return {
                "success": False,
                "error": "Invalid user ID.",
            }

        result = await get_user_settings_operation(
            database=database,
            user_id=user_id,
        )

        if not result.get("success"):
            return result

        settings_document = result.get("user_settings")

        if not isinstance(settings_document, dict):
            return {
                "success": False,
                "error": "User settings could not be retrieved.",
            }

        settings = UserSettings.model_validate(settings_document.get("settings") or {})

        return {
            "success": True,
            "user_id": user_id,
            "settings": settings.model_dump(),
        }

    except ValidationError:
        logger.exception("Stored user settings failed validation.")

        return {
            "success": False,
            "error": "Stored user settings are invalid.",
        }

    except Exception:
        logger.exception("Failed to retrieve user settings.")

        return {
            "success": False,
            "error": "Failed to retrieve user settings.",
        }


async def update_user_settings(
    database: Any,
    user_id: ObjectId,
    new_settings: dict[str, Any],
) -> dict[str, Any]:
    try:
        if not isinstance(user_id, ObjectId):
            return {
                "success": False,
                "error": "Invalid user ID.",
            }

        if not isinstance(new_settings, dict) or not new_settings:
            return {
                "success": False,
                "error": "No settings provided for update.",
            }

        current_result = await get_user_settings_operation(
            database=database,
            user_id=user_id,
        )

        if not current_result.get("success"):
            return current_result

        current_document = current_result.get("user_settings") or {}

        current_settings = UserSettings.model_validate(
            current_document.get("settings") or {}
        )

        merged_settings = current_settings.model_dump()

        for section, values in new_settings.items():
            if section not in merged_settings or not isinstance(values, dict):
                return {
                    "success": False,
                    "error": f"Invalid settings section: {section}.",
                }

            merged_settings[section].update(values)

        validated_settings = UserSettings.model_validate(merged_settings)

        result = await update_user_settings_operation(
            database=database,
            user_id=user_id,
            new_settings=validated_settings,
        )

        if not result.get("success"):
            return result

        updated_document = result.get("user_settings") or {}

        updated_settings = UserSettings.model_validate(
            updated_document.get("settings") or {}
        )

        return {
            "success": True,
            "user_id": user_id,
            "settings": updated_settings.model_dump(),
        }

    except ValidationError as error:
        logger.warning(
            "User settings validation failed: %s",
            error,
        )

        return {
            "success": False,
            "error": "One or more settings values are invalid.",
        }

    except Exception:
        logger.exception("Failed to update user settings.")

        return {
            "success": False,
            "error": "Failed to update user settings.",
        }
