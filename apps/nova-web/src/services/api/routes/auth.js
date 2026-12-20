import { apiRequest } from "../client.js";

const endpoint = "/auth";

export async function registerUser(username, password) {
  return apiRequest(`${endpoint}/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      username,
      password,
    }),
  });
}

export async function loginUser(username, password) {
  return apiRequest(`${endpoint}/login`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      username,
      password,
    }),
  });
}

export async function refreshToken() {
  return apiRequest(`${endpoint}/refresh`, {
    method: "POST",
    credentials: "include",
  });
}

export async function logoutUser(accessToken) {
  return apiRequest(`${endpoint}/logout`, {
    method: "POST",
    credentials: "include",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });
}
