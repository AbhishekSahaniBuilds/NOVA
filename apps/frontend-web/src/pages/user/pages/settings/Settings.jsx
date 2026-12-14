import {
  Check,
  LoaderCircle,
  LockKeyhole,
  MessageSquare,
  RotateCcw,
  Save,
  Shield,
  UserRound,
} from "lucide-react";
import { useEffect, useState } from "react";

import FadeButton from "../../../../components/button/fade/FadeButton.jsx";
import HighlightButton from "../../../../components/button/highlight/HighlightButton.jsx";
import { useUserSettings } from "../../../../contexts/UserSettingsContext.jsx";
import { getMe, updateMe } from "../../../../services/api/routes/users.js";
import {
  getAccessToken,
  refreshSession,
} from "../../../../services/authService.js";

import styles from "./Settings.module.css";

function normalizeSettings(settings) {
  return {
    chat: {
      save_history: settings?.chat?.save_history ?? true,
      code_highlighting: settings?.chat?.code_highlighting ?? true,
    },
    notifications: {
      enabled: settings?.notifications?.enabled ?? true,
      task_completion: settings?.notifications?.task_completion ?? true,
    },
    privacy: {
      personalization: settings?.privacy?.personalization ?? true,
    },
  };
}

async function getValidAccessToken() {
  let token = getAccessToken();

  if (!token) {
    await refreshSession();
    token = getAccessToken();
  }

  if (!token) {
    throw new Error("Your session has expired. Please sign in again.");
  }

  return token;
}

function extractUsername(response) {
  const candidates = [
    response?.user?.username,
    response?.data?.user?.username,
    response?.data?.username,
    response?.user?.data?.username,
    response?.username,
  ];

  return (
    candidates.find((value) => typeof value === "string" && value.trim()) || ""
  );
}

function SettingsSection({ icon: Icon, title, description, children }) {
  return (
    <section className={styles.section}>
      <div className={styles.sectionHeader}>
        <div className={styles.sectionIcon}>
          <Icon size={19} />
        </div>

        <div className={styles.sectionHeading}>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
      </div>

      <div className={styles.sectionContent}>{children}</div>
    </section>
  );
}

function SettingToggle({
  id,
  title,
  description,
  checked,
  disabled = false,
  onChange,
}) {
  return (
    <div className={`${styles.settingRow} ${disabled ? styles.disabled : ""}`}>
      <div className={styles.settingInfo}>
        <label htmlFor={id}>{title}</label>
        <p>{description}</p>
      </div>

      <label className={styles.switch} htmlFor={id}>
        <input
          id={id}
          type="checkbox"
          role="switch"
          checked={checked}
          disabled={disabled}
          onChange={(event) => onChange(event.target.checked)}
        />

        <span className={styles.switchTrack}>
          <span className={styles.switchThumb} />
        </span>
      </label>
    </div>
  );
}

function AccountField({
  id,
  label,
  value,
  onChange,
  placeholder,
  type = "text",
  disabled = false,
  autoComplete,
}) {
  return (
    <div className={styles.accountField}>
      <label htmlFor={id}>{label}</label>

      <input
        id={id}
        className={styles.accountInput}
        type={type}
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        disabled={disabled}
        autoComplete={autoComplete}
      />
    </div>
  );
}

function SettingsForm({ initialSettings }) {
  const { saveSettings } = useUserSettings();

  const [settings, setSettings] = useState(() =>
    normalizeSettings(initialSettings),
  );
  const [savedSettings, setSavedSettings] = useState(() =>
    normalizeSettings(initialSettings),
  );

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [saveStatus, setSaveStatus] = useState("");

  const [username, setUsername] = useState("");
  const [savedUsername, setSavedUsername] = useState("");
  const [profileLoading, setProfileLoading] = useState(true);
  const [usernameSaving, setUsernameSaving] = useState(false);
  const [usernameError, setUsernameError] = useState("");
  const [usernameStatus, setUsernameStatus] = useState("");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordSaving, setPasswordSaving] = useState(false);
  const [passwordError, setPasswordError] = useState("");
  const [passwordStatus, setPasswordStatus] = useState("");

  const hasChanges = JSON.stringify(settings) !== JSON.stringify(savedSettings);

  const hasUsernameChanges = username.trim() !== savedUsername;

  useEffect(() => {
    let active = true;

    async function loadProfile() {
      try {
        setProfileLoading(true);
        setUsernameError("");

        const token = await getValidAccessToken();
        const response = await getMe(token);

        if (!active) return;

        const currentUsername = extractUsername(response);

        if (!currentUsername) {
          throw new Error("Unable to retrieve your username.");
        }

        setUsername(currentUsername);
        setSavedUsername(currentUsername);
      } catch (err) {
        if (active) {
          setUsernameError(
            err.message || "Unable to load your account information.",
          );
        }
      } finally {
        if (active) {
          setProfileLoading(false);
        }
      }
    }

    loadProfile();

    return () => {
      active = false;
    };
  }, []);

  function updateSetting(section, key, value) {
    setSettings((current) => ({
      ...current,
      [section]: {
        ...current[section],
        [key]: value,
      },
    }));

    setSaveStatus("");
    setError("");
  }

  async function handleSave(event) {
    event.preventDefault();

    if (!hasChanges || saving) return;

    try {
      setSaving(true);
      setError("");
      setSaveStatus("");

      const updated = await saveSettings(settings);
      const normalized = normalizeSettings(updated);

      setSettings(normalized);
      setSavedSettings(normalized);
      setSaveStatus("Your settings have been saved.");
    } catch (err) {
      setError(err.message || "Unable to save your settings.");
    } finally {
      setSaving(false);
    }
  }

  async function handleUsernameSave() {
    const nextUsername = username.trim();

    if (!nextUsername || !hasUsernameChanges || usernameSaving) return;

    try {
      setUsernameSaving(true);
      setUsernameError("");
      setUsernameStatus("");

      const token = await getValidAccessToken();

      const response = await updateMe(
        token,
        nextUsername,
        undefined,
        undefined,
      );

      if (response?.success === false) {
        throw new Error(response.message || "Unable to update username.");
      }

      const updatedUsername = extractUsername(response) || nextUsername;

      setUsername(updatedUsername);
      setSavedUsername(updatedUsername);
      setUsernameStatus("Your username has been updated.");
    } catch (err) {
      setUsernameError(err.message || "Unable to update username.");
    } finally {
      setUsernameSaving(false);
    }
  }

  async function handlePasswordChange() {
    if (passwordSaving) return;

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordError("Please complete all password fields.");
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordError("Your new passwords do not match.");
      return;
    }

    if (currentPassword === newPassword) {
      setPasswordError("Your new password must be different.");
      return;
    }

    try {
      setPasswordSaving(true);
      setPasswordError("");
      setPasswordStatus("");

      const token = await getValidAccessToken();

      const response = await updateMe(
        token,
        undefined,
        currentPassword,
        newPassword,
      );

      if (response?.success === false) {
        throw new Error(response.message || "Unable to change password.");
      }

      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordStatus("Your password has been changed.");
    } catch (err) {
      setPasswordError(err.message || "Unable to change your password.");
    } finally {
      setPasswordSaving(false);
    }
  }

  function handleReset() {
    setSettings(savedSettings);
    setError("");
    setSaveStatus("");
  }

  return (
    <main className={styles.page}>
      {error && (
        <div className={styles.errorMessage} role="alert">
          <span>{error}</span>
        </div>
      )}

      {saveStatus && (
        <div className={styles.successMessage} role="status">
          <Check size={17} />
          <span>{saveStatus}</span>
        </div>
      )}

      <form className={styles.settingsForm} onSubmit={handleSave}>
        <SettingsSection
          icon={MessageSquare}
          title="Chat"
          description="Control how NOVA handles your conversations."
        >
          <SettingToggle
            id="save-history"
            title="Save conversation history"
            description="Allow NOVA to save your conversation history (does not apply to chats created intentionally)."
            checked={settings.chat.save_history}
            onChange={(value) => updateSetting("chat", "save_history", value)}
          />

          <div className={styles.settingDivider} />

          <SettingToggle
            id="code-highlighting"
            title="Code highlighting"
            description="Enable syntax highlighting when displaying code in conversations."
            checked={settings.chat.code_highlighting}
            onChange={(value) =>
              updateSetting("chat", "code_highlighting", value)
            }
          />
        </SettingsSection>

        <SettingsSection
          icon={Shield}
          title="Privacy"
          description="Control how NOVA uses your personal context."
        >
          <SettingToggle
            id="personalization"
            title="Personalization"
            description="Allow NOVA to use saved context to personalize its responses and remember relevant preferences."
            checked={settings.privacy.personalization}
            onChange={(value) =>
              updateSetting("privacy", "personalization", value)
            }
          />

          <div className={styles.privacyNotice}>
            <Shield size={16} />
            <p>
              Disabling personalization stops NOVA from using and updating saved
              personal context. Existing context is not automatically deleted.
            </p>
          </div>
        </SettingsSection>

        <SettingsSection
          icon={UserRound}
          title="Account"
          description="Manage your NOVA account information."
        >
          {usernameError && (
            <div className={styles.accountError} role="alert">
              {usernameError}
            </div>
          )}

          {usernameStatus && (
            <div className={styles.accountSuccess} role="status">
              <Check size={15} />
              {usernameStatus}
            </div>
          )}

          <AccountField
            id="account-username"
            label="Username"
            value={username}
            onChange={(event) => {
              setUsername(event.target.value);
              setUsernameError("");
              setUsernameStatus("");
            }}
            placeholder="Your username"
            disabled={profileLoading || usernameSaving}
            autoComplete="username"
          />

          <div className={styles.accountActions}>
            <HighlightButton
              type="button"
              className={styles.accountButton}
              disabled={
                profileLoading ||
                usernameSaving ||
                !hasUsernameChanges ||
                !username.trim()
              }
              onClick={handleUsernameSave}
            >
              {usernameSaving ? (
                <LoaderCircle size={16} className={styles.spinner} />
              ) : (
                <Save size={16} />
              )}
              {usernameSaving ? "Updating..." : "Update username"}
            </HighlightButton>
          </div>

          {profileLoading && (
            <div className={styles.accountLoading}>
              <LoaderCircle size={15} className={styles.spinner} />
              Loading account information...
            </div>
          )}
        </SettingsSection>

        <SettingsSection
          icon={LockKeyhole}
          title="Security"
          description="Update your account password."
        >
          {passwordError && (
            <div className={styles.accountError} role="alert">
              {passwordError}
            </div>
          )}

          {passwordStatus && (
            <div className={styles.accountSuccess} role="status">
              <Check size={15} />
              {passwordStatus}
            </div>
          )}

          <div className={styles.securityFields}>
            <AccountField
              id="current-password"
              label="Current password"
              value={currentPassword}
              onChange={(event) => {
                setCurrentPassword(event.target.value);
                setPasswordError("");
                setPasswordStatus("");
              }}
              placeholder="Enter current password"
              type="password"
              autoComplete="current-password"
            />

            <AccountField
              id="new-password"
              label="New password"
              value={newPassword}
              onChange={(event) => {
                setNewPassword(event.target.value);
                setPasswordError("");
                setPasswordStatus("");
              }}
              placeholder="Enter new password"
              type="password"
              autoComplete="new-password"
            />

            <AccountField
              id="confirm-password"
              label="Confirm new password"
              value={confirmPassword}
              onChange={(event) => {
                setConfirmPassword(event.target.value);
                setPasswordError("");
                setPasswordStatus("");
              }}
              placeholder="Confirm new password"
              type="password"
              autoComplete="new-password"
            />
          </div>

          <div className={styles.accountActions}>
            <HighlightButton
              type="button"
              className={styles.accountButton}
              disabled={
                passwordSaving ||
                !currentPassword ||
                !newPassword ||
                !confirmPassword
              }
              onClick={handlePasswordChange}
            >
              {passwordSaving ? (
                <LoaderCircle size={16} className={styles.spinner} />
              ) : (
                <LockKeyhole size={16} />
              )}
              {passwordSaving ? "Updating..." : "Change password"}
            </HighlightButton>
          </div>
        </SettingsSection>

        <div className={styles.saveBar}>
          <div className={styles.saveInformation}>
            {hasChanges ? (
              <span className={styles.unsaved}>You have unsaved changes.</span>
            ) : (
              <span className={styles.saved}>
                <Check size={15} />
                All changes saved
              </span>
            )}
          </div>

          <div className={styles.saveActions}>
            <FadeButton
              type="button"
              className={styles.resetButton}
              onClick={handleReset}
              disabled={!hasChanges || saving}
            >
              <RotateCcw size={15} />
              Reset
            </FadeButton>

            <HighlightButton
              type="submit"
              className={styles.saveButton}
              disabled={!hasChanges || saving}
            >
              {saving ? (
                <LoaderCircle size={16} className={styles.spinner} />
              ) : (
                <Save size={16} />
              )}

              {saving ? "Saving..." : "Save changes"}
            </HighlightButton>
          </div>
        </div>
      </form>

      <p className={styles.desktopNotice}>
        More settings and customization options are available in NOVA Desktop.
      </p>
    </main>
  );
}

export default function Settings() {
  const { settings, loading, error } = useUserSettings();

  if (loading) {
    return (
      <main className={styles.page}>
        <div className={styles.loadingState}>
          <LoaderCircle className={styles.spinner} size={25} />
          <p>Loading your settings...</p>
        </div>
      </main>
    );
  }

  if (error || !settings) {
    return (
      <main className={styles.page}>
        <div className={styles.errorMessage} role="alert">
          <span>{error || "Unable to load your settings."}</span>
        </div>
      </main>
    );
  }

  return (
    <SettingsForm key={JSON.stringify(settings)} initialSettings={settings} />
  );
}
