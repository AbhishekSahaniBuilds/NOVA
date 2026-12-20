import { chat } from "./api/routes/chat";
import { getAllMessages } from "./api/routes/messages";

export async function getOrderedMessages(
  accessToken,
  conversationId,
  chatPage = 1,
) {
  const pageSize = 50;
  const skip = (chatPage - 1) * pageSize;

  const response = await getAllMessages(
    accessToken,
    conversationId,
    skip,
    pageSize,
  );

  if (!response?.success || !Array.isArray(response.messages)) {
    throw new Error("Failed to retrieve conversation messages.");
  }

  return [...response.messages].sort(
    (a, b) => new Date(a.created_at) - new Date(b.created_at),
  );
}

export async function chatAgent(accessToken, conversation_id, message) {
  const result = await chat(accessToken, conversation_id, message);

  return {
    user: message,
    assistant: result.content,
  };
}
