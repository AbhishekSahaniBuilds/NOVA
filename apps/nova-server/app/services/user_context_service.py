import json
import logging
import re
from collections.abc import Awaitable, Callable
from difflib import SequenceMatcher
from typing import Any

from bson import ObjectId
from pydantic import ValidationError

from app.database import user_context_operations
from app.database.models import UserContext
from app.services import strip_provider_metadata

logger = logging.getLogger(__name__)

LIST_CONTEXT_FIELDS = (
    "interests",
    "skills",
    "goals",
    "memories",
    "other_context",
)
UPDATE_FIELDS = {"communication", *LIST_CONTEXT_FIELDS}


def validate_user_context(context: Any) -> dict[str, Any] | None:
    if isinstance(context, UserContext):
        return context.model_dump()
    if not isinstance(context, dict):
        return None
    try:
        return UserContext.model_validate(context).model_dump()
    except ValidationError:
        return None


def empty_context_update() -> dict[str, Any]:
    return {
        "communication": {"set": {}, "remove": []},
        **{field: {"add": [], "remove": []} for field in LIST_CONTEXT_FIELDS},
    }


def validate_context_update(update: Any) -> dict[str, Any] | None:
    if not isinstance(update, dict) or set(update) != UPDATE_FIELDS:
        return None

    validated = empty_context_update()
    communication = update.get("communication")
    if not isinstance(communication, dict) or set(communication) != {"set", "remove"}:
        return None
    if not isinstance(communication["set"], dict) or not isinstance(
        communication["remove"], list
    ):
        return None
    if any(not isinstance(key, str) or not key.strip() for key in communication["set"]):
        return None
    if any(
        not isinstance(value, str) or not value.strip()
        for value in communication["remove"]
    ):
        return None
    validated["communication"] = {
        "set": {
            key.strip(): value
            for key, value in communication["set"].items()
            if value is not None
        },
        "remove": [value.strip() for value in communication["remove"]],
    }

    for field in LIST_CONTEXT_FIELDS:
        operation = update.get(field)
        if not isinstance(operation, dict) or set(operation) != {"add", "remove"}:
            return None
        if not isinstance(operation["add"], list) or not isinstance(
            operation["remove"], list
        ):
            return None
        if any(
            not isinstance(item, str) or not item.strip()
            for item in operation["add"] + operation["remove"]
        ):
            return None
        validated[field] = {
            "add": [item.strip() for item in operation["add"]],
            "remove": [item.strip() for item in operation["remove"]],
        }

    return validated


def normalize_context_text(value: str) -> str:
    value = value.replace("\x00", "").casefold().strip()
    value = re.sub(r"[^\w\s]", " ", value)
    return re.sub(r"\s+", " ", value)


def _same_context_item(left: str, right: str) -> bool:
    a = normalize_context_text(left)
    b = normalize_context_text(right)
    if not a or not b:
        return False
    if a == b:
        return True
    similarity = SequenceMatcher(None, a, b).ratio()
    a_tokens = set(a.split())
    b_tokens = set(b.split())
    overlap = len(a_tokens & b_tokens) / max(1, len(a_tokens | b_tokens))
    return similarity >= 0.90 or overlap >= 0.88


def _remove_list_items(existing: list[str], removals: list[str]) -> list[str]:
    if not removals:
        return existing.copy()
    result = []
    for item in existing:
        if not any(_same_context_item(item, removal) for removal in removals):
            result.append(item)
    return result


def _add_list_items(existing: list[str], additions: list[str]) -> list[str]:
    result = existing.copy()
    for item in additions:
        if not any(_same_context_item(item, current) for current in result):
            result.append(item)
    return result


def apply_context_update(
    existing_context: dict[str, Any] | UserContext,
    proposed_update: dict[str, Any],
) -> dict[str, Any] | None:
    existing = validate_user_context(existing_context)
    update = validate_context_update(proposed_update)
    if existing is None or update is None:
        return None

    result = {
        key: value.copy() if isinstance(value, (dict, list)) else value
        for key, value in existing.items()
    }

    communication = result["communication"].copy()
    for key in update["communication"]["remove"]:
        communication.pop(key, None)
    for key, value in update["communication"]["set"].items():
        communication[key] = value
    result["communication"] = communication

    for field in LIST_CONTEXT_FIELDS:
        values = result[field]
        values = _remove_list_items(values, update[field]["remove"])
        values = _add_list_items(values, update[field]["add"])
        result[field] = values

    return result


async def get_user_context(database: Any, user_id: ObjectId) -> dict[str, Any]:
    if not isinstance(user_id, ObjectId):
        return {"success": False, "error": "Invalid user ID."}
    result = await user_context_operations.get_user_context(
        database=database, user_id=user_id
    )
    if not result.get("success"):
        return strip_provider_metadata(result)
    document = result.get("user_context") or {}
    context = (
        validate_user_context(document.get("context", {})) or UserContext().model_dump()
    )
    return {"success": True, "user_id": user_id, "user_context": context}


async def update_user_context(
    database: Any,
    user_id: ObjectId,
    new_context: dict[str, Any] | UserContext,
) -> dict[str, Any]:
    if not isinstance(user_id, ObjectId):
        return {"success": False, "error": "Invalid user ID."}
    validated = validate_user_context(new_context)
    if validated is None:
        return {"success": False, "error": "Invalid user context."}
    result = await user_context_operations.update_user_context(
        database=database,
        user_id=user_id,
        new_context=UserContext.model_validate(validated),
    )
    if not result.get("success"):
        return strip_provider_metadata(result)
    document = result.get("user_context") or {}
    return {
        "success": True,
        "user_id": user_id,
        "user_context": validate_user_context(document.get("context", {})) or validated,
    }


async def delete_user_context(database: Any, user_id: ObjectId) -> dict[str, Any]:
    if not isinstance(user_id, ObjectId):
        return {"success": False, "error": "Invalid user ID."}
    return strip_provider_metadata(
        await user_context_operations.delete_user_context(
            database=database, user_id=user_id
        )
    )


async def process_context_update(
    database: Any,
    user_id: ObjectId,
    proposed_update: dict[str, Any],
) -> dict[str, Any]:
    update = validate_context_update(proposed_update)
    if update is None:
        return {
            "success": False,
            "error": "SecondaryAI proposed an invalid context update.",
        }

    current_result = await get_user_context(database, user_id)
    if not current_result.get("success"):
        return strip_provider_metadata(current_result)

    existing = current_result["user_context"]
    updated = apply_context_update(existing, update)
    if updated is None:
        return {"success": False, "error": "Failed to apply the context update."}
    if updated == existing:
        return {
            "success": True,
            "updated": False,
            "user_id": user_id,
            "user_context": existing,
        }

    result = await update_user_context(database, user_id, updated)
    if result.get("success"):
        result["updated"] = True
    return strip_provider_metadata(result)


async def extract_user_context(
    messages: list[dict[str, Any]],
    existing_context: dict[str, Any],
    extractor: Callable[[list[dict[str, Any]], dict[str, Any]], Awaitable[Any]],
) -> dict[str, Any]:
    if not messages:
        return {"success": False, "error": "No conversation messages were provided."}
    validated_existing = validate_user_context(existing_context)
    if validated_existing is None:
        return {"success": False, "error": "Existing user context is invalid."}
    try:
        extracted = await extractor(messages, validated_existing)
        if isinstance(extracted, str):
            extracted = json.loads(extracted)
        validated = validate_context_update(extracted)
        if validated is None:
            raise ValueError("Context extractor returned an invalid update structure.")
        return {"success": True, "context_update": validated}
    except (json.JSONDecodeError, TypeError, ValueError, ValidationError):
        logger.warning("SecondaryAI returned an invalid context update.")
        return {"success": False, "error": "Failed to extract a valid context update."}
    except Exception:
        logger.exception("User context extraction failed.")
        return {"success": False, "error": "User context extraction failed."}
