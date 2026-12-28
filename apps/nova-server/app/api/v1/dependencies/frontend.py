from fastapi import HTTPException, Request, status

from app.core.frontend import (
    FRONTEND_CAPABILITIES,
    FrontendCapability,
    FrontendContext,
    FrontendIdentifier,
)

FRONTEND_HEADER = "X-NOVA-Client"


def _frontend_error(
    code: str,
    message: str,
    *,
    supported_frontends: list[str] | None = None,
) -> HTTPException:
    detail: dict[str, object] = {
        "code": code,
        "message": message,
    }

    if supported_frontends is not None:
        detail["supported_frontends"] = supported_frontends

    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=detail,
    )


async def get_frontend_context(request: Request) -> FrontendContext:
    raw_identifier = request.headers.get(FRONTEND_HEADER)

    if raw_identifier is None:
        raise _frontend_error(
            "frontend_identifier_missing",
            f"{FRONTEND_HEADER} header is required.",
        )

    normalized_identifier = raw_identifier.strip().lower()

    if not normalized_identifier:
        raise _frontend_error(
            "frontend_identifier_invalid",
            f"{FRONTEND_HEADER} header cannot be empty.",
        )

    try:
        identifier = FrontendIdentifier(normalized_identifier)
    except ValueError:
        raise _frontend_error(
            "frontend_identifier_unsupported",
            "The requested frontend identifier is unsupported.",
            supported_frontends=[
                frontend.value for frontend in FrontendIdentifier
            ],
        ) from None

    frontend_context = FrontendContext(
        identifier=identifier,
        capabilities=FRONTEND_CAPABILITIES[identifier],
    )
    request.state.frontend_context = frontend_context

    return frontend_context


def require_frontend_capability(
    frontend_context: FrontendContext,
    capability: FrontendCapability,
) -> None:
    if frontend_context.supports(capability):
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={
            "code": "frontend_capability_unavailable",
            "message": (
                f"{capability.value} is not available for "
                f"{frontend_context.identifier.value}."
            ),
            "frontend": frontend_context.identifier.value,
            "capability": capability.value,
        },
    )
