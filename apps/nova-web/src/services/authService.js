import {
  loginUser,
  logoutUser,
  refreshToken,
  registerUser,
} from "./api/routes/auth.js";

import { configureAuthHandlers } from "./api/client.js";
import { getMe } from "./api/routes/users.js";

let accessToken = null;
let currentUser = null;
let refreshPromise = null;

function getStatus(error) {
  return error?.status ?? error?.response?.status;
}

function getToken(response) {
  return (
    response?.tokens?.access_token ??
    response?.access_token ??
    response?.data?.tokens?.access_token ??
    response?.data?.access_token ??
    null
  );
}

function clearSession() {
  accessToken = null;
  currentUser = null;
}

export function getAccessToken() {
  return accessToken;
}

export function getCachedUser() {
  return currentUser;
}

export async function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const response = await refreshToken();
      const token = getToken(response);

      if (!token) {
        throw new Error("Refresh response contains no access token.");
      }

      accessToken = token;

      return token;
    })().finally(() => {
      refreshPromise = null;
    });
  }

  return refreshPromise;
}

export async function getCurrentUser() {
  if (!accessToken) {
    throw new Error("Access token is unavailable.");
  }

  const response = await getMe(accessToken);
  const user = response?.user ?? response?.data?.user ?? null;

  if (!user) {
    throw new Error("User data is missing from the API response.");
  }

  currentUser = user;

  return currentUser;
}

export async function checkSession() {
  try {
    if (!accessToken) {
      await refreshSession();
    }

    return await getCurrentUser();
  } catch (error) {
    if (getStatus(error) === 401) {
      clearSession();
      return null;
    }

    throw error;
  }
}

export async function login(username, password) {
  clearSession();

  try {
    const response = await loginUser(username, password);
    const token = getToken(response);

    if (!token) {
      throw new Error("Login response contains no access token.");
    }

    accessToken = token;

    return await getCurrentUser();
  } catch (error) {
    clearSession();
    throw error;
  }
}

export async function register(username, password) {
  return await registerUser(username, password);
}

export async function logout() {
  try {
    if (!accessToken) {
      await refreshSession();
    }

    await logoutUser(accessToken);
  } catch (error) {
    if (getStatus(error) !== 401) {
      throw error;
    }
  } finally {
    clearSession();
  }
}

export async function isAuthenticated() {
  return Boolean(await checkSession());
}

export function invalidateSession() {
  clearSession();

  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("nova:session-expired"));
  }
}

configureAuthHandlers({
  getAccessToken,
  refreshSession,
  invalidateSession,
});
