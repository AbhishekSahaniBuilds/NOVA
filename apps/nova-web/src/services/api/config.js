const configuredBaseURL = import.meta.env.VITE_API_URL;

if (!configuredBaseURL?.trim()) {
  throw new Error("VITE_API_URL is not configured.");
}

export const API_BASE_URL = configuredBaseURL.trim().replace(/\/+$/, "");

export const API_VERSION = "v1";

export const API_URL = `${API_BASE_URL}/api/${API_VERSION}`;
