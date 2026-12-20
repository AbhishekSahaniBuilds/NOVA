import { apiRequest } from "../client.js";

const conversation_segment = "/conversations";
const message_segment = "/messages";

function getHeaders(accessToken) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }

  return {
    Authorization: `Bearer ${accessToken}`,
    "Content-Type": "application/json",
  };
}

export async function getAllMessages(accessToken, conversationId, skip, limit) {
  const params = new URLSearchParams({
    skip: String(skip),
    limit: String(limit),
  });
  return apiRequest(
    `${conversation_segment}/${encodeURIComponent(conversationId)}${message_segment}/?${params}`,
    {
      method: "GET",
      headers: getHeaders(accessToken),
    },
  );
}

export async function getMessage(accessToken, conversationId, messageId) {
  return apiRequest(
    `${conversation_segment}/${encodeURIComponent(conversationId)}${message_segment}/${encodeURIComponent(messageId)}`,
    {
      method: "GET",
      headers: getHeaders(accessToken),
    },
  );
}

export async function updateMessage(
  accessToken,
  conversationId,
  messageId,
  content,
) {
  return apiRequest(
    `${conversation_segment}/${encodeURIComponent(conversationId)}${message_segment}/${encodeURIComponent(messageId)}`,
    {
      method: "PATCH",
      headers: getHeaders(accessToken),
      body: JSON.stringify({ content }),
    },
  );
}

export async function deleteMessage(accessToken, conversationId, messageId) {
  return apiRequest(
    `${conversation_segment}/${encodeURIComponent(conversationId)}${message_segment}/${encodeURIComponent(messageId)}`,
    {
      method: "DELETE",
      headers: getHeaders(accessToken),
    },
  );
}
