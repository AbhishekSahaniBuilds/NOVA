import {
  Check,
  LoaderCircle,
  LockKeyhole,
  MessageSquare,
  RotateCcw,
  Save,
  Shield,
  Trash2,
  UserRound,
} from "lucide-react";
import { useEffect, useState } from "react";

import FadeButton from "../../../../components/button/fade/FadeButton.jsx";
import HighlightButton from "../../../../components/button/highlight/HighlightButton.jsx";
import { useUserSettings } from "../../../../contexts/useUserSettings.js";
import {
  deleteMe,
  getMe,
  updateMe,
} from "../../../../services/api/routes/users.js";
import {
  getAccessToken,
  logout,
  refreshSession,
} from "../../../../services/authService.js";
import {
  AccountField,
  SettingToggle,
  SettingsSection,
} from "./components/SettingsControls.jsx";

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

  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");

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

  async function handleDeleteAccount(event) {
    event.preventDefault();

    if (deleting || !deletePassword) return;

    try {
      setDeleting(true);
      setDeleteError("");

      const token = await getValidAccessToken();
      const response = await deleteMe(token, deletePassword);

      if (response?.success === false) {
        throw new Error(
          response.detail ||
            response.message ||
            "Unable to delete your account.",
        );
      }

      try {
        await logout();
      } catch {
        // logout clears the in-memory session in its finally block.
      }

      localStorage.removeItem("lastChat");
      window.dispatchEvent(new Event("nova:last-chat-changed"));
      window.location.replace("/");
    } catch (err) {
      setDeleteError(err.message || "Unable to delete your account.");
      setDeleting(false);
    }
  }

  function closeDeleteDialog() {
    if (deleting) return;
    setDeleteDialogOpen(false);
    setDeletePassword("");
    setDeleteError("");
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

        <SettingsSection
          icon={Trash2}
          title="Danger Zone"
          description="Permanently remove your NOVA account."
        >
          <div className={styles.dangerZone}>
            <div className={styles.dangerInformation}>
              <h3>Delete account</h3>
              <p>
                Permanently delete your account and its associated data. This
                action cannot be undone.
              </p>
            </div>

            <button
              type="button"
              className={styles.deleteButton}
              onClick={() => {
                setDeleteError("");
                setDeletePassword("");
                setDeleteDialogOpen(true);
              }}
              disabled={deleting}
            >
              <Trash2 size={16} />
              Delete account
            </button>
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

      {deleteDialogOpen && (
        <div
          className={styles.dialogOverlay}
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeDeleteDialog();
          }}
        >
          <section
            className={styles.deleteDialog}
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-account-title"
            aria-describedby="delete-account-description"
          >
            <div className={styles.deleteDialogIcon}>
              <Trash2 size={21} />
            </div>

            <h2 id="delete-account-title">Delete your account?</h2>

            <p id="delete-account-description">
              This permanently deletes your NOVA account. You will be signed
              out, and this action cannot be undone.
            </p>

            <label className={styles.deleteConfirmationField}>
              Enter your <strong>current password</strong> to confirm
              <input
                type="password"
                value={deletePassword}
                onChange={(event) => {
                  setDeletePassword(event.target.value);
                  setDeleteError("");
                }}
                placeholder="Enter your current password"
                autoComplete="current-password"
                autoFocus
                disabled={deleting}
              />
            </label>

            {deleteError && (
              <div className={styles.deleteError} role="alert">
                {deleteError}
              </div>
            )}

            <div className={styles.deleteDialogActions}>
              <button
                type="button"
                className={styles.cancelDeleteButton}
                onClick={closeDeleteDialog}
                disabled={deleting}
              >
                Cancel
              </button>

              <button
                type="button"
                className={styles.confirmDeleteButton}
                onClick={handleDeleteAccount}
                disabled={deleting || !deletePassword}
              >
                {deleting ? (
                  <LoaderCircle size={16} className={styles.spinner} />
                ) : (
                  <Trash2 size={16} />
                )}
                {deleting ? "Deleting..." : "Permanently delete"}
              </button>
            </div>
          </section>
        </div>
      )}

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
