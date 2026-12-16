import { useContext } from "react";

import { UserSettingsContext } from "./UserSettingsContext.js";

export function useUserSettings() {
  const context = useContext(UserSettingsContext);

  if (!context) {
    throw new Error(
      "useUserSettings must be used inside UserSettingsProvider.",
    );
  }

  return context;
}
