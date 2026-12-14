import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

import { getAccessToken, refreshSession } from "../services/authService.js";

import {
  getUserSettings,
  updateUserSettings,
} from "../services/userSettingsService.js";

const UserSettingsContext = createContext(null);

export function UserSettingsProvider({ children }) {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const getToken = useCallback(async () => {
    let token = getAccessToken();

    if (!token) {
      await refreshSession();
      token = getAccessToken();
    }

    if (!token) {
      throw new Error("Your session has expired. Please sign in again.");
    }

    return token;
  }, []);

  const refreshSettings = useCallback(async () => {
    try {
      setError("");

      const token = await getToken();
      const result = await getUserSettings(token);

      setSettings(result);
      return result;
    } catch (err) {
      setError(err.message || "Unable to load user settings.");
      throw err;
    }
  }, [getToken]);

  const saveSettings = useCallback(
    async (newSettings) => {
      const token = await getToken();
      const updated = await updateUserSettings(token, newSettings);

      setSettings(updated);
      return updated;
    },
    [getToken],
  );

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const token = await getToken();
        const result = await getUserSettings(token);

        if (active) {
          setSettings(result);
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Unable to load user settings.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    initialize();

    return () => {
      active = false;
    };
  }, [getToken]);

  return (
    <UserSettingsContext.Provider
      value={{
        settings,
        loading,
        error,
        refreshSettings,
        saveSettings,
      }}
    >
      {children}
    </UserSettingsContext.Provider>
  );
}

export function useUserSettings() {
  const context = useContext(UserSettingsContext);

  if (!context) {
    throw new Error(
      "useUserSettings must be used inside UserSettingsProvider.",
    );
  }

  return context;
}
