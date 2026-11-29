import { apiRequest } from "../client.js";

const endpoint = "/conversations";

function getHeaders(accessToken) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }

  return {
    Authorization: `Bearer ${accessToken}`,
    "Content-Type": "application/json",
  };
}

export function getUserTimezone() {
  return Intl.DateTimeFormat().resolvedOptions().timeZone;
}

export function formatLocalDateTime(timestamp) {
  if (!timestamp) return "";

  const date = new Date(timestamp);

  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export async function createConversation(
  accessToken,
  title = "New conversation",
) {
  return apiRequest(endpoint, {
    method: "POST",
    headers: getHeaders(accessToken),
    body: JSON.stringify({ title }),
  });
}

export async function getAllConversations(accessToken, skip = 0, limit = 20) {
  const params = new URLSearchParams({
    skip: String(skip),
    limit: String(limit),
  });

  return apiRequest(`${endpoint}/?${params}`, {
    method: "GET",
    headers: getHeaders(accessToken),
  });
}

export async function getConversation(accessToken, conversationId) {
  return apiRequest(`${endpoint}/${encodeURIComponent(conversationId)}`, {
    method: "GET",
    headers: getHeaders(accessToken),
  });
}

export async function updateConversation(
  accessToken,
  conversationId,
  updates = {},
) {
  const payload = {};

  if (updates.title !== undefined) {
    payload.title = updates.title;
  }

  if (updates.isArchived !== undefined) {
    payload.is_archived = updates.isArchived;
  }

  if (Object.keys(payload).length === 0) {
    throw new Error("No update data provided.");
  }

  return apiRequest(`${endpoint}/${encodeURIComponent(conversationId)}`, {
    method: "PATCH",
    headers: getHeaders(accessToken),
    body: JSON.stringify(payload),
  });
}

export async function deleteConversation(accessToken, conversationId) {
  return apiRequest(`${endpoint}/${encodeURIComponent(conversationId)}`, {
    method: "DELETE",
    headers: getHeaders(accessToken),
  });
}
