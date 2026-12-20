import styles from "../Settings.module.css";

export function SettingsSection({ icon: Icon, title, description, children }) {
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

export function SettingToggle({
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

export function AccountField({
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
