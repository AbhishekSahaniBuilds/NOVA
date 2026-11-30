import { API_URL } from "./config.js";

export class APIError extends Error {
  constructor(message, status, data) {
    super(message);
    this.name = "APIError";
    this.status = status;
    this.data = data;
  }
}

export async function apiRequest(endpoint, options = {}) {
  const normalizedEndpoint = endpoint.startsWith("/")
    ? endpoint
    : `/${endpoint}`;

  const url = `${API_URL}${normalizedEndpoint}`;

  let response;

  try {
    response = await fetch(url, {
      ...options,
      credentials: options.credentials ?? "include",
      cache: options.cache ?? "no-store",
      headers: {
        Accept: "application/json",
        ...options.headers,
      },
    });
  } catch (error) {
    throw new Error("Unable to connect to NOVA backend.", { cause: error });
  }

  const contentType = response.headers.get("content-type") || "";

  let data;

  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  } else {
    data = await response.text().catch(() => null);
  }

  if (!response.ok) {
    const detail =
      data?.detail || data?.message || data || `HTTP ${response.status}`;

    let message;

    if (response.status >= 500) {
      message = "NOVA is temporarily unavailable. Please try again.";
    } else {
      message =
        typeof detail === "string"
          ? detail
          : JSON.stringify(detail, null, 2);
    }

    throw new APIError(message, response.status, data);
  }

  return data;
}
