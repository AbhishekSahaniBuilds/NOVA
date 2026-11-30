import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.agents.chat_agent import process_chat
from app.api.v1.dependencies.authentication import get_current_user
from app.api.v1.routes.conversations import get_database
from app.api.v1.schemas.messages import CreateMessageSchema
from app.models.prompt import UserPrompt
from app.services import conversation_service, message_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/")
async def chat(
    prompt: UserPrompt,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    try:
        database = get_database(request)

        conversation = await conversation_service.get_conversation(
            database=database,
            current_user=current_user,
            conversation_id=prompt.conversation_id,
        )

        if not conversation.get("success"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )

        history_result = await message_service.get_conversation_messages(
            database=database,
            conversation_id=prompt.conversation_id,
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

        response = await process_chat(
            main_ai_client=request.app.state.groq_client,
            content=prompt.content,
            message_history=message_history,
            control_mode=prompt.control_mode,
            tool_approval=prompt.tool_approval,
        )

        if not response.get("success"):
            logger.error("Chat processing failed.")

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to process your message.",
            )

        if prompt.tool_approval is None:
            user_message = await message_service.create_message(
                database=database,
                current_user=current_user,
                conversation_id=prompt.conversation_id,
                message_data=CreateMessageSchema(
                    role="user",
                    content=prompt.content,
                ),
            )

            if not user_message.get("success"):
                logger.error("Failed to save user message.")

                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Unable to save your message.",
                )

            assistant_content = response.get("content")

            if assistant_content:
                assistant_message = await message_service.create_message(
                    database=database,
                    current_user=current_user,
                    conversation_id=prompt.conversation_id,
                    message_data=CreateMessageSchema(
                        role="assistant",
                        content=assistant_content,
                    ),
                )

                if not assistant_message.get("success"):
                    logger.error("Failed to save assistant message.")

                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Response generated, but unable to save it.",
                    )

        timestamp_result = await conversation_service.update_conversation_timestamp(
            database=database,
            current_user=current_user,
            conversation_id=prompt.conversation_id,
        )

        if not timestamp_result.get("success"):
            logger.warning("Failed to update conversation timestamp.")

        return {
            "success": True,
            "content": response["content"],
            "tool_calls": response.get("tool_calls", []),
            "pending_tool_calls": response.get("pending_tool_calls", []),
            "approval_required": response.get("approval_required", False),
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Unexpected error in chat endpoint.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected server error occurred.",
        )
