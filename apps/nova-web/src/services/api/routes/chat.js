import { invalidateSession, refreshSession } from "../../authService.js";
import {
  APIError,
  apiRequest,
  createRequestOptions,
} from "../client.js";
import { API_URL } from "../config.js";

async function getResponseError(response) {
  const contentType = response.headers.get("content-type") || "";

  let data;

  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  } else {
    data = await response.text().catch(() => null);
  }

  const detail =
    data?.detail || data?.message || data || `HTTP ${response.status}`;

  const message =
    response.status >= 500
      ? "NOVA is temporarily unavailable. Please try again."
      : typeof detail === "string"
        ? detail
        : JSON.stringify(detail, null, 2);

  return new APIError(message, response.status, data);
}

async function getStreamingToken(token) {
  if (token) return token;

  try {
    return await refreshSession();
  } catch (error) {
    if (error.status === 401) {
      invalidateSession();
    }

    throw error;
  }
}

async function sendStreamingRequest({
  token,
  conversation_id,
  content,
  signal,
  onStart,
  onToken,
}) {
  let response;

  try {
    response = await fetch(
      `${API_URL}/chat/`,
      createRequestOptions(
        {
          method: "POST",
          signal,
          headers: {
            Accept: "text/event-stream",
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            conversation_id,
            content,
            control_mode: false,
          }),
        },
        token,
      ),
    );
  } catch (error) {
    if (error.name === "AbortError") throw error;

    throw new Error("Unable to connect to NOVA Server.", {
      cause: error,
    });
  }

  if (!response.ok) {
    throw await getResponseError(response);
  }

  if (!response.body) {
    throw new Error("NOVA Server did not provide a readable response stream.");
  }

  onStart?.();

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";
  let completedResponse = null;

  function processEvent(eventBlock) {
    const dataLines = eventBlock
      .split("\n")
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart());

    if (!dataLines.length) return;

    let eventData;

    try {
      eventData = JSON.parse(dataLines.join("\n"));
    } catch {
      throw new Error("NOVA returned an invalid streaming event.");
    }

    if (eventData.type === "token") {
      if (typeof eventData.content === "string") {
        onToken?.(eventData.content);
      }
      return;
    }

    if (eventData.type === "done") {
      completedResponse = eventData;
      return;
    }

    if (eventData.type === "error") {
      throw new Error(eventData.error || "NOVA encountered a streaming error.");
    }
  }

  try {
    while (true) {
      const { value, done } = await reader.read();

      if (done) {
        buffer += decoder.decode();
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      buffer = buffer.replace(/\r\n/g, "\n");

      let boundary;

      while ((boundary = buffer.indexOf("\n\n")) !== -1) {
        const eventBlock = buffer.slice(0, boundary);
        buffer = buffer.slice(boundary + 2);

        processEvent(eventBlock);
      }
    }

    buffer = buffer.replace(/\r\n/g, "\n");

    if (buffer.trim()) {
      processEvent(buffer);
    }

    if (!completedResponse) {
      throw new Error("NOVA ended the stream before completing the response.");
    }

    return {
      success: true,
      content: completedResponse.content || "",
      tool_calls: completedResponse.tool_calls || [],
      pending_tool_calls: completedResponse.pending_tool_calls || [],
      approval_required: completedResponse.approval_required || false,
    };
  } finally {
    reader.releaseLock();
  }
}

export async function chatStream({
  token,
  conversation_id,
  content,
  signal,
  onStart,
  onToken,
}) {
  token = await getStreamingToken(token);

  try {
    return await sendStreamingRequest({
      token,
      conversation_id,
      content,
      signal,
      onStart,
      onToken,
    });
  } catch (error) {
    if (error.name === "AbortError" || error.status !== 401) {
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

    return sendStreamingRequest({
      token,
      conversation_id,
      content,
      signal,
      onStart,
      onToken,
    });
  }
}

export async function chat({ token, conversation_id, content }) {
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
    apiRequest("/chat/", {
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

export async function renameMessage({
  token,
  conversation_id,
  message_id,
  content,
}) {
  return apiRequest(
    `/chat/${encodeURIComponent(conversation_id)}/messages/${encodeURIComponent(message_id)}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ content }),
    },
  );
}
