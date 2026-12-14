import { apiRequest } from "../client.js";

const endpoint = "/settings/";

function getHeaders(accessToken) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }

  return {
    Authorization: `Bearer ${accessToken}`,
    "Content-Type": "application/json",
  };
}

export async function fetchUserSettings(accessToken) {
  return apiRequest(endpoint, {
    method: "GET",
    headers: getHeaders(accessToken),
  });
}

export async function patchUserSettings(accessToken, newSettings) {
  return apiRequest(endpoint, {
    method: "PATCH",
    headers: getHeaders(accessToken),
    body: JSON.stringify(newSettings),
  });
}
