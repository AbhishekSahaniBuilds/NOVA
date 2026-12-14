import {
  Check,
  LoaderCircle,
  MessageSquare,
  RotateCcw,
  Save,
  Shield,
} from "lucide-react";
import { useState } from "react";

import FadeButton from "../../../../components/button/fade/FadeButton.jsx";
import HighlightButton from "../../../../components/button/highlight/HighlightButton.jsx";
import { useUserSettings } from "../../../../contexts/UserSettingsContext.jsx";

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

  const hasChanges = JSON.stringify(settings) !== JSON.stringify(savedSettings);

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
