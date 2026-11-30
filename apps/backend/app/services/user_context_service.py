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

logger = logging.getLogger(__name__)


def validate_user_context(context: Any) -> dict[str, Any] | None:
    if isinstance(context, UserContext):
        return context.model_dump()

    if not isinstance(context, dict):
        return None

    try:
        return UserContext.model_validate(context).model_dump()
    except ValidationError:
        logger.warning("Rejected invalid user context data.")
        return None


def normalize_context_text(value: str) -> str:
    value = value.replace("\x00", "").replace("<", "&lt;").replace(">", "&gt;")
    value = value.casefold().strip()
    value = re.sub(r"[^\w\s]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value


def is_duplicate_context(
    new_value: str,
    existing_values: list[str],
) -> bool:
    normalized_new = normalize_context_text(new_value)

    if not normalized_new:
        return True

    new_tokens = set(normalized_new.split())

    for existing_value in existing_values:
        normalized_existing = normalize_context_text(existing_value)

        if not normalized_existing:
            continue

        if normalized_new == normalized_existing:
            return True

        existing_tokens = set(normalized_existing.split())

        if not new_tokens or not existing_tokens:
            continue

        similarity = SequenceMatcher(
            None,
            normalized_new,
            normalized_existing,
        ).ratio()

        intersection = len(new_tokens & existing_tokens)
        union = len(new_tokens | existing_tokens)

        token_similarity = intersection / union if union else 0

        if similarity >= 0.86 or token_similarity >= 0.80:
            return True

    return False


def has_meaningful_value(value: Any) -> bool:
    if value is None:
        return False

    if isinstance(value, str):
        return bool(value.strip())

    if isinstance(value, (list, dict)):
        return bool(value)

    return True


def merge_values(existing: Any, proposed: Any) -> Any:
    if not has_meaningful_value(proposed):
        return existing

    if not has_meaningful_value(existing):
        return proposed

    if isinstance(existing, dict) and isinstance(proposed, dict):
        merged = existing.copy()

        for key, value in proposed.items():
            if key in merged:
                merged[key] = merge_values(merged[key], value)
            elif has_meaningful_value(value):
                merged[key] = value

        return merged

    if isinstance(existing, list) and isinstance(proposed, list):
        merged = existing.copy()

        existing_strings = [item for item in merged if isinstance(item, str)]

        for item in proposed:
            if not has_meaningful_value(item):
                continue

            if isinstance(item, str):
                if is_duplicate_context(item, existing_strings):
                    continue

                merged.append(item.strip())
                existing_strings.append(item.strip())

            elif item not in merged:
                merged.append(item)

        return merged

    if isinstance(existing, str) and isinstance(proposed, str):
        if normalize_context_text(existing) == normalize_context_text(proposed):
            return existing

    return proposed


async def get_user_context(
    database: Any,
    user_id: ObjectId,
) -> dict[str, Any]:
    if not isinstance(user_id, ObjectId):
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Invalid user ID.",
        }

    result = await user_context_operations.get_user_context(
        database=database,
        user_id=user_id,
    )

    if not result.get("success"):
        return result

    document = result.get("user_context") or {}
    context = validate_user_context(document.get("context", {}))

    if context is None:
        logger.warning("Stored user context is invalid for user %s.", user_id)
        context = UserContext().model_dump()

    return {
        "provider": "mongodb",
        "success": True,
        "user_id": user_id,
        "user_context": context,
    }


async def update_user_context(
    database: Any,
    user_id: ObjectId,
    new_context: dict[str, Any] | UserContext,
) -> dict[str, Any]:
    validated_context = validate_user_context(new_context)

    if validated_context is None:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Invalid user context.",
        }

    result = await user_context_operations.update_user_context(
        database=database,
        user_id=user_id,
        new_context=UserContext.model_validate(validated_context),
    )

    if not result.get("success"):
        return result

    document = result.get("user_context") or {}

    return {
        "provider": "mongodb",
        "success": True,
        "user_id": user_id,
        "user_context": validate_user_context(document.get("context", {}))
        or validated_context,
    }


def merge_user_context(
    existing_context: dict[str, Any] | UserContext,
    proposed_context: dict[str, Any] | UserContext,
) -> dict[str, Any] | None:
    existing = validate_user_context(existing_context)
    proposed = validate_user_context(proposed_context)

    if existing is None or proposed is None:
        return None

    return merge_values(existing, proposed)


async def delete_user_context(
    database: Any,
    user_id: ObjectId,
) -> dict[str, Any]:
    if not isinstance(user_id, ObjectId):
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Invalid user ID.",
        }

    return await user_context_operations.delete_user_context(
        database=database,
        user_id=user_id,
    )


async def process_context_update(
    database: Any,
    user_id: ObjectId,
    proposed_context: dict[str, Any] | UserContext,
) -> dict[str, Any]:
    proposed = validate_user_context(proposed_context)

    if proposed is None:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "SecondaryAI proposed an invalid context structure.",
        }

    current_result = await get_user_context(database, user_id)

    if not current_result.get("success"):
        return current_result

    existing = current_result["user_context"]

    merged_context = merge_user_context(
        existing_context=existing,
        proposed_context=proposed,
    )

    if merged_context is None:
        return {
            "provider": "mongodb",
            "success": False,
            "error": "Failed to merge user context.",
        }

    if merged_context == existing:
        logger.info("No new user context to save for user %s.", user_id)

        return {
            "provider": "mongodb",
            "success": True,
            "updated": False,
            "user_id": user_id,
            "user_context": existing,
        }

    result = await update_user_context(
        database=database,
        user_id=user_id,
        new_context=merged_context,
    )

    if result.get("success"):
        result["updated"] = True

    return result


async def extract_user_context(
    messages: list[dict[str, Any]],
    extractor: Callable[[list[dict[str, Any]]], Awaitable[Any]],
) -> dict[str, Any]:
    if not messages:
        return {
            "success": False,
            "error": "No conversation messages were provided.",
        }

    try:
        extracted = await extractor(messages)

        if isinstance(extracted, str):
            extracted = json.loads(extracted)

        if not isinstance(extracted, dict):
            raise ValueError("Context extractor did not return an object.")

        validated = validate_user_context(extracted)

        if validated is None:
            raise ValueError("Context extractor returned an invalid context.")

        return {
            "success": True,
            "user_context": validated,
        }

    except (json.JSONDecodeError, TypeError, ValueError, ValidationError) as error:
        logger.warning("User context extraction failed: %s", error)

        return {
            "success": False,
            "error": "Failed to extract valid user context.",
        }

    except Exception:
        logger.exception("Unexpected error during user context extraction.")

        return {
            "success": False,
            "error": "User context extraction failed.",
        }
