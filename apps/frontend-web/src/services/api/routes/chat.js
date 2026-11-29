import {
  getAccessToken,
  invalidateSession,
  refreshSession,
} from "../../authService.js";
import { apiRequest } from "../client.js";

export async function chat({ conversation_id, content }) {
  let token = getAccessToken();

  if (!token) {
    try {
      token = await refreshSession();
    } catch (error) {
      if (error.status === 401) {
        invalidateSession();
      }

      throw error;
    }
  }

  const send = (accessToken) =>
    apiRequest("/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({
        conversation_id,
        content,
        control_mode: false,
      }),
    });

  try {
    return await send(token);
  } catch (error) {
    if (error.status !== 401) {
      throw error;
    }

    try {
      token = await refreshSession();
    } catch (refreshError) {
      if (refreshError.status === 401) {
        invalidateSession();
      }

      throw refreshError;
    }

    return await send(token);
  }
}
