import { API_URL } from "./config.js";

export const NOVA_CLIENT_HEADER = "X-NOVA-Client";
export const NOVA_CLIENT_IDENTIFIER = "web";

let authHandlers = {
  getAccessToken: null,
  refreshSession: null,
  invalidateSession: null,
};

export class APIError extends Error {
  constructor(message, status, data) {
    super(message);
    this.name = "APIError";
    this.status = status;
    this.data = data;
  }
}

export function configureAuthHandlers(handlers) {
  authHandlers = {
    getAccessToken: handlers.getAccessToken,
    refreshSession: handlers.refreshSession,
    invalidateSession: handlers.invalidateSession,
  };
}

function getStatus(error) {
  return error?.status ?? error?.response?.status;
}

function isAuthEndpoint(endpoint) {
  const path = endpoint.split("?")[0].split("#")[0];

  return [
    "/auth/login",
    "/auth/register",
    "/auth/refresh",
    "/auth/logout",
  ].some((route) => path.endsWith(route));
}

export function createRequestOptions(options, accessToken = null) {
  const headers = new Headers(options.headers || {});

  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  headers.set(NOVA_CLIENT_HEADER, NOVA_CLIENT_IDENTIFIER);

  return {
    ...options,
    credentials: options.credentials ?? "include",
    cache: options.cache ?? "no-store",
    headers: {
      Accept: "application/json",
      ...Object.fromEntries(headers.entries()),
    },
  };
}

async function parseResponse(response) {
  const contentType = response.headers.get("content-type") || "";

  if (contentType.includes("application/json")) {
    return response.json().catch(() => null);
  }

  return response.text().catch(() => null);
}

function createAPIError(response, data) {
  const detail =
    data?.detail || data?.message || data || `HTTP ${response.status}`;

  let message;

  if (response.status >= 500) {
    message = "NOVA is temporarily unavailable. Please try again.";
  } else {
    message =
      typeof detail === "string" ? detail : JSON.stringify(detail, null, 2);
  }

  return new APIError(message, response.status, data);
}

async function sendRequest(url, options, accessToken = null) {
  let response;

  try {
    response = await fetch(url, createRequestOptions(options, accessToken));
  } catch (error) {
    throw new Error("Unable to connect to NOVA Server.", {
      cause: error,
    });
  }

  return response;
}

export async function apiRequest(endpoint, options = {}) {
  const normalizedEndpoint = endpoint.startsWith("/")
    ? endpoint
    : `/${endpoint}`;

  const url = `${API_URL}${normalizedEndpoint}`;

  const originalHeaders = new Headers(options.headers || {});
  const hasAuthorization = originalHeaders.has("Authorization");

  const response = await sendRequest(url, options);

  const shouldRefresh =
    response.status === 401 &&
    hasAuthorization &&
    !isAuthEndpoint(normalizedEndpoint) &&
    typeof authHandlers.refreshSession === "function";

  if (shouldRefresh) {
    let refreshedToken;

    try {
      refreshedToken = await authHandlers.refreshSession();

      if (!refreshedToken) {
        refreshedToken = authHandlers.getAccessToken?.();
      }

      if (!refreshedToken) {
        throw new Error("Token refresh returned no access token.");
      }
    } catch (error) {
      if (getStatus(error) === 401) {
        authHandlers.invalidateSession?.();
      }

      throw error;
    }

    const retryResponse = await sendRequest(url, options, refreshedToken);

    if (retryResponse.status === 401) {
      authHandlers.invalidateSession?.();
    }

    const retryData = await parseResponse(retryResponse);

    if (!retryResponse.ok) {
      throw createAPIError(retryResponse, retryData);
    }

    return retryData;
  }

  const data = await parseResponse(response);

  if (!response.ok) {
    throw createAPIError(response, data);
  }

  return data;
}
