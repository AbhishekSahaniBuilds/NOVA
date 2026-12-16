import { apiRequest } from "../client.js";

const endpoint = "/users";

export async function getMe(accessToken) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }

  return apiRequest(`${endpoint}/me`, {
    method: "GET",
    cache: "no-store",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}

export async function updateMe(
  accessToken,
  username,
  current_password,
  new_password,
) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }

  return apiRequest(`${endpoint}/me`, {
    method: "PATCH",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      username,
      current_password,
      new_password,
    }),
  });
}

export async function deleteMe(accessToken, currentPassword) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }

  if (!currentPassword) {
    throw new Error("Current password is required.");
  }

  return apiRequest(`${endpoint}/me`, {
    method: "DELETE",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ current_password: currentPassword }),
  });
}
