from typing import Any


def strip_provider_metadata(value: Any) -> Any:
    """Remove internal provider metadata before results leave a business service."""
    if isinstance(value, dict):
        return {
            key: strip_provider_metadata(nested)
            for key, nested in value.items()
            if key != "provider"
        }
    if isinstance(value, list):
        return [strip_provider_metadata(item) for item in value]
    if isinstance(value, tuple):
        return tuple(strip_provider_metadata(item) for item in value)
    return value