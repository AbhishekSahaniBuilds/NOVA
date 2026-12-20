from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.routes.messages import router as message_router
from app.api.v1.schemas import conversations as conversations_schema
from app.services import conversation_service

router = APIRouter()
router.include_router(message_router)


def handle_service_error(result: dict):
    error = result.get("error")

    if error == "Invalid conversation ID":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    if error == "Conversation does not exist":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error,
        )

    if error == "Conversation already exists":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=error,
        )

    if error in {
        "No update data provided",
        "No valid update data provided",
        "Update values cannot be null",
    }:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    if error == "Invalid pagination parameters":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=error,
        )

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=error or "Conversation operation failed",
    )


def get_database(request: Request):
    database = getattr(request.app.state, "mongodb_database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )

    return database


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create a conversation",
    description="Create a new conversation for the authenticated user.",
    responses={400: {"description": "The request data is invalid."}, 503: {"description": "Database unavailable."}},
)
async def create_conversation(
    request: Request,
    body: conversations_schema.CreateConversationSchema,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await conversation_service.create_conversation(
        database=database,
        current_user=current_user,
        conversation_data=body,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "conversation_id": result.get("conversation_id"),
    }


@router.get(
    "/",
    summary="List conversations",
    description="List the authenticated user's conversations, ordered from most recently updated.",
)
async def get_all_conversations(
    request: Request,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await conversation_service.get_user_conversations(
        database=database,
        current_user=current_user,
        skip=skip,
        limit=limit,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "conversations": result.get("conversations"),
        "skip": result.get("skip"),
        "limit": result.get("limit"),
    }


@router.get(
    "/{conversation_id}",
    summary="Get a conversation",
    description="Retrieve one conversation owned by the authenticated user.",
)
async def get_conversation(
    request: Request,
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await conversation_service.get_conversation(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "conversation": result.get("conversation"),
    }


@router.patch(
    "/{conversation_id}",
    summary="Update a conversation",
    description="Partially update a conversation title or archive status.",
)
async def update_conversation(
    request: Request,
    conversation_id: str,
    body: conversations_schema.UpdateConversationSchema,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    update_data = body.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    result = await conversation_service.update_conversation(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        update_data=update_data,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "conversation": result.get("conversation"),
    }


@router.delete(
    "/{conversation_id}",
    summary="Delete a conversation",
    description="Delete a conversation and its messages for the authenticated user.",
)
async def delete_conversation(
    request: Request,
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await conversation_service.delete_conversation(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "deleted_conversation_id": result.get("deleted_conversation_id"),
        "deleted_messages": result.get("deleted_messages", 0),
    }
