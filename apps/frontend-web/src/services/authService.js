import {
  loginUser,
  logoutUser,
  refreshToken,
  registerUser,
} from "./api/routes/auth.js";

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

function getData(response) {
  return response?.data ?? response;
}

function clearSession() {
  accessToken = null;
  currentUser = null;
}

export function getAccessToken() {
  return accessToken;
}

export async function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = (async () => {
      const response = await refreshToken();
      const token = getToken(response);

      if (!token) {
        throw new Error("Refresh response contains no access token");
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
    throw new Error("Access token is unavailable");
  }

  const response = await getMe(accessToken);
  currentUser = response?.user ?? response?.data?.user ?? null;

  if (!currentUser) {
    throw new Error("User data is missing from the API response");
  }

  return currentUser;
}

export async function checkSession() {
  if (!accessToken) {
    try {
      await refreshSession();
    } catch (error) {
      clearSession();

      if (getStatus(error) === 401) {
        return null;
      }

      throw error;
    }
  }

  try {
    return await getCurrentUser();
  } catch (error) {
    if (getStatus(error) !== 401) {
      throw error;
    }
  }

  clearSession();

  try {
    await refreshSession();
    return await getCurrentUser();
  } catch (error) {
    clearSession();

    if (getStatus(error) === 401) {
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
      throw new Error("Login response contains no access token");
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
    if (accessToken) {
      await logoutUser(accessToken);
    }
  } finally {
    clearSession();
  }
}

export async function isAuthenticated() {
  return Boolean(await checkSession());
}
