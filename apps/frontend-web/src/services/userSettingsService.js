import {
  fetchUserSettings,
  patchUserSettings,
} from "./api/routes/userSettings.js";

const CACHE_DURATION = 5 * 60 * 1000;

let settingsCache = null;
let cacheTimestamp = 0;
let pendingRequest = null;
let cacheVersion = 0;

function cloneSettings(settings) {
  return structuredClone(settings);
}

function validateAccessToken(accessToken) {
  if (!accessToken) {
    throw new Error("Access token is required.");
  }
}

function isCacheValid() {
  return settingsCache !== null && Date.now() - cacheTimestamp < CACHE_DURATION;
}

function extractSettings(response) {
  if (!response || response.success === false) {
    throw new Error(response?.error || "Unable to retrieve user settings.");
  }

  if (
    !response.settings ||
    typeof response.settings !== "object" ||
    Array.isArray(response.settings)
  ) {
    throw new Error("Invalid user settings response from NOVA backend.");
  }

  return response.settings;
}

export async function getUserSettings(
  accessToken,
  { forceRefresh = false } = {},
) {
  validateAccessToken(accessToken);

  if (!forceRefresh && isCacheValid()) {
    return cloneSettings(settingsCache);
  }

  if (!forceRefresh && pendingRequest) {
    return cloneSettings(await pendingRequest);
  }

  const requestVersion = ++cacheVersion;

  const request = (async () => {
    const response = await fetchUserSettings(accessToken);
    const settings = extractSettings(response);

    if (requestVersion === cacheVersion) {
      settingsCache = cloneSettings(settings);
      cacheTimestamp = Date.now();
    }

    return settings;
  })();

  pendingRequest = request;

  try {
    return cloneSettings(await request);
  } finally {
    if (pendingRequest === request) {
      pendingRequest = null;
    }
  }
}

export async function updateUserSettings(accessToken, newSettings) {
  validateAccessToken(accessToken);

  if (
    !newSettings ||
    typeof newSettings !== "object" ||
    Array.isArray(newSettings)
  ) {
    throw new Error("Invalid settings update.");
  }

  const response = await patchUserSettings(accessToken, newSettings);
  const updatedSettings = response?.settings;

  if (
    updatedSettings &&
    typeof updatedSettings === "object" &&
    !Array.isArray(updatedSettings)
  ) {
    settingsCache = cloneSettings(updatedSettings);
    cacheTimestamp = Date.now();
    cacheVersion++;
    pendingRequest = null;

    return cloneSettings(settingsCache);
  }

  if (response?.success === false) {
    throw new Error(response.error || "Unable to update user settings.");
  }

  if (settingsCache) {
    settingsCache = {
      ...settingsCache,
      ...Object.fromEntries(
        Object.entries(newSettings).map(([section, values]) => [
          section,
          {
            ...(settingsCache[section] || {}),
            ...values,
          },
        ]),
      ),
    };

    cacheTimestamp = Date.now();
    cacheVersion++;
    pendingRequest = null;

    return cloneSettings(settingsCache);
  }

  throw new Error("Invalid settings update response from NOVA backend.");
}

export function invalidateUserSettingsCache() {
  settingsCache = null;
  cacheTimestamp = 0;
  cacheVersion++;
  pendingRequest = null;
}

export function clearUserSettingsCache() {
  invalidateUserSettingsCache();
}
