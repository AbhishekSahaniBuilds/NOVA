from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.schemas import messages as messages_schema
from app.services import message_service

router = APIRouter(prefix="/{conversation_id}/messages", tags=["Messages"])


def handle_service_error(result: dict):
    error = result.get("error")

    if error in {"Invalid message ID", "Invalid conversation ID"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error,
        )

    if error in {"Message does not exist", "Conversation does not exist"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=error,
        )

    if error == "Message already exists":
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
        detail=error or "Message operation failed",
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
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a user message",
    description="Add a user-authored message to a conversation.",
)
async def create_message(
    request: Request,
    conversation_id: str,
    body: messages_schema.CreateMessageSchema,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    if body.role != "user":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only user messages can be created directly.",
        )

    result = await message_service.create_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_data=body,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "message": result.get("message_id"),
    }


@router.get(
    "",
    summary="List conversation messages",
    description="Retrieve a page of messages in a conversation.",
)
async def get_all_messages(
    request: Request,
    conversation_id: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await message_service.get_conversation_messages(
        database=database,
        conversation_id=conversation_id,
        current_user=current_user,
        skip=skip,
        limit=limit,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "messages": result.get("messages"),
        "skip": result.get("skip"),
        "limit": result.get("limit"),
    }


@router.get(
    "/{message_id}",
    summary="Get a message",
    description="Retrieve one message from a conversation.",
)
async def get_message(
    request: Request,
    conversation_id: str,
    message_id: str,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await message_service.get_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "message": result.get("message"),
    }


@router.patch(
    "/{message_id}",
    summary="Update a message",
    description="Partially update a user-authored message.",
)
async def update_message(
    request: Request,
    conversation_id: str,
    message_id: str,
    body: messages_schema.UpdateMessageSchema,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await message_service.get_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )
    if not result.get("success"):
        handle_service_error(result)

    if result["message"].get("role") == "assistant":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can't modify assistant's message",
        )

    update_data = body.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    result = await message_service.update_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
        update_data=update_data,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "message": result.get("message"),
    }


@router.delete(
    "/{message_id}",
    summary="Delete a message",
    description="Delete a user-authored message.",
)
async def delete_message(
    request: Request,
    conversation_id: str,
    message_id: str,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await message_service.get_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )
    if not result.get("success"):
        handle_service_error(result)

    if result["message"].get("role") == "assistant":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can't delete assistant's message",
        )

    result = await message_service.delete_message(
        database=database,
        current_user=current_user,
        conversation_id=conversation_id,
        message_id=message_id,
    )

    if not result.get("success"):
        handle_service_error(result)

    return {
        "success": True,
        "deleted_message": result.get("deleted_message", 0),
    }
