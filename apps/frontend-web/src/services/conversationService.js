import {
  createConversation as createConversationRoute,
  deleteConversation as deleteConversationRoute,
  getAllConversations as getAllConversationsRoute,
  getConversation as getConversationRoute,
  updateConversation as updateConversationRoute,
} from "./api/routes/conversations.js";

export async function createConversation(
  accessToken,
  title = "New conversation",
) {
  return createConversationRoute(accessToken, title);
}

export async function getAllConversations(accessToken, skip = 0, limit = 20) {
  return getAllConversationsRoute(accessToken, skip, limit);
}

export async function getConversation(accessToken, conversationId) {
  return getConversationRoute(accessToken, conversationId);
}

export async function renameConversation(accessToken, conversationId, title) {
  return updateConversationRoute(accessToken, conversationId, {
    title,
  });
}

export async function archiveConversation(accessToken, conversationId) {
  return updateConversationRoute(accessToken, conversationId, {
    isArchived: true,
  });
}

export async function restoreConversation(accessToken, conversationId) {
  return updateConversationRoute(accessToken, conversationId, {
    isArchived: false,
  });
}

export async function deleteConversation(accessToken, conversationId) {
  return deleteConversationRoute(accessToken, conversationId);
}
