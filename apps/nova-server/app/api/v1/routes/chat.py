import json
import logging

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.agents.chat_agent import (
    process_chat,
    rename_message as rename_chat_message,
    stream_chat,
)
from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.dependencies.frontend import (
    get_frontend_context,
    require_frontend_capability,
)
from app.api.v1.routes.conversations import get_database
from app.api.v1.schemas.messages import CreateMessageSchema, EditMessageSchema
from app.core.frontend import FrontendCapability, FrontendContext
from app.models.prompt import UserPrompt
from app.services import conversation_service, message_service

logger = logging.getLogger(__name__)

router = APIRouter()


def get_authenticated_user_id(current_user):
    if isinstance(current_user, dict):
        value = (
            current_user.get("_id")
            or current_user.get("id")
            or current_user.get("user_id")
        )
    else:
        value = (
            getattr(current_user, "_id", None)
            or getattr(current_user, "id", None)
            or getattr(current_user, "user_id", None)
        )

    if isinstance(value, ObjectId):
        return value

    if value is not None and ObjectId.is_valid(str(value)):
        return ObjectId(str(value))

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authenticated user ID is invalid.",
    )


def encode_sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.patch(
    "/{conversation_id}/messages/{message_id}",
    summary="Rename a Message",
    description=(
        "Delete the selected message and all subsequent messages, "
        "then send the renamed message to NOVA."
    ),
)
async def rename_message(
    conversation_id: str,
    message_id: str,
    body: EditMessageSchema,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    database = get_database(request)

    result = await rename_chat_message(
        main_ai_client=request.app.state.groq_client,
        secondary_ai_client=getattr(request.app.state, "gemini_client", None),
        conversation_id=conversation_id,
        message_id=message_id,
        content=body.content,
        database=database,
        current_user=current_user,
    )

    if not result.get("success"):
        error = result.get("error", "")

        if error in {"Invalid conversation ID", "Invalid message ID"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error,
            )

        if error in {"Conversation does not exist", "Message does not exist"}:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error,
            )

        if error == "Only user-authored messages can be renamed.":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error,
            )

        if error in {
            "Unable to regenerate NOVA's response.",
            "NOVA generated an empty response.",
        }:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=error,
            )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error or "Unable to rename message.",
        )

    return result


@router.post(
    "/",
    summary="Chat with NOVA",
    description=(
        "Send a prompt to NOVA, approve or deny proposed tools, "
        "and receive a JSON or streaming response."
    ),
)
async def chat(
    prompt: UserPrompt,
    request: Request,
    frontend_context: FrontendContext = Depends(get_frontend_context),
    current_user: dict = Depends(get_current_user),
):
    try:
        if prompt.control_mode or prompt.tool_approval is not None:
            require_frontend_capability(
                frontend_context,
                FrontendCapability.CONTROL_MODE,
            )

        database = get_database(request)
        user_id = get_authenticated_user_id(current_user)

        conversation_id = prompt.conversation_id
        message_history = []

        if conversation_id:
            conversation = await conversation_service.get_conversation(
                database=database,
                current_user=current_user,
                conversation_id=conversation_id,
            )

            if not conversation.get("success"):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found.",
                )

            history_result = await message_service.get_conversation_messages(
                database=database,
                conversation_id=conversation_id,
                current_user=current_user,
                skip=0,
                limit=100,
            )

            if not history_result.get("success"):
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Unable to retrieve conversation history.",
                )

            message_history = history_result.get("messages", [])

        if not prompt.control_mode and prompt.tool_approval is None:

            async def event_stream():
                generated_content = ""

                try:
                    if conversation_id:
                        user_message = await message_service.create_message(
                            database=database,
                            current_user=current_user,
                            conversation_id=conversation_id,
                            message_data=CreateMessageSchema(
                                role="user",
                                content=prompt.content,
                            ),
                        )

                        if not user_message.get("success"):
                            raise RuntimeError("Unable to save your message.")

                    async for token in stream_chat(
                        main_ai_client=request.app.state.groq_client,
                        secondary_ai_client=getattr(
                            request.app.state,
                            "gemini_client",
                            None,
                        ),
                        database=database,
                        user_id=user_id,
                        content=prompt.content,
                        message_history=message_history,
                    ):
                        generated_content += token

                        yield encode_sse(
                            {
                                "type": "token",
                                "content": token,
                            }
                        )

                    if not generated_content.strip():
                        raise RuntimeError("NOVA generated an empty response.")

                    if conversation_id:
                        assistant_message = await message_service.create_message(
                            database=database,
                            current_user=current_user,
                            conversation_id=conversation_id,
                            message_data=CreateMessageSchema(
                                role="assistant",
                                content=generated_content,
                            ),
                        )

                        if not assistant_message.get("success"):
                            raise RuntimeError(
                                "Response generated, but unable to save it."
                            )

                        await conversation_service.update_conversation_timestamp(
                            database=database,
                            current_user=current_user,
                            conversation_id=conversation_id,
                        )

                    yield encode_sse(
                        {
                            "type": "done",
                            "content": generated_content,
                            "tool_calls": [],
                            "pending_tool_calls": [],
                            "approval_required": False,
                        }
                    )

                except Exception:
                    logger.exception("Chat streaming failed.")

                    yield encode_sse(
                        {
                            "type": "error",
                            "error": (
                                "NOVA encountered an error while generating "
                                "your response."
                            ),
                        }
                    )

            return StreamingResponse(
                event_stream(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache, no-transform",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                },
            )

        response = await process_chat(
            main_ai_client=request.app.state.groq_client,
            secondary_ai_client=getattr(
                request.app.state,
                "gemini_client",
                None,
            ),
            database=database,
            user_id=user_id,
            content=prompt.content,
            message_history=message_history,
            control_mode=prompt.control_mode,
            tool_approval=prompt.tool_approval,
        )

        if not response.get("success"):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to process your message.",
            )

        if prompt.tool_approval is None and conversation_id:
            user_message = await message_service.create_message(
                database=database,
                current_user=current_user,
                conversation_id=conversation_id,
                message_data=CreateMessageSchema(
                    role="user",
                    content=prompt.content,
                ),
            )

            if not user_message.get("success"):
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Unable to save your message.",
                )

            assistant_content = response.get("content")

            if assistant_content:
                assistant_message = await message_service.create_message(
                    database=database,
                    current_user=current_user,
                    conversation_id=conversation_id,
                    message_data=CreateMessageSchema(
                        role="assistant",
                        content=assistant_content,
                    ),
                )

                if not assistant_message.get("success"):
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Response generated, but unable to save it.",
                    )

        if conversation_id:
            await conversation_service.update_conversation_timestamp(
                database=database,
                current_user=current_user,
                conversation_id=conversation_id,
            )

        return {
            "success": True,
            "content": response.get("content", ""),
            "tool_calls": response.get("tool_calls", []),
            "pending_tool_calls": response.get(
                "pending_tool_calls",
                [],
            ),
            "approval_required": response.get(
                "approval_required",
                False,
            ),
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Unexpected error in chat endpoint.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected server error occurred.",
        )
