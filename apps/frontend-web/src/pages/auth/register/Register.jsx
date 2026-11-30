import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Eye,
  EyeOff,
  LockKeyhole,
  Orbit,
  UserPlus,
  UserRound,
} from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { register } from "../../../services/authService.js";
import styles from "./Register.module.css";

import FadeButton from "../../../components/button/fade/FadeButton.jsx";
import HighlightButton from "../../../components/button/highlight/HighlightButton.jsx";

export default function Register() {
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);
  const submitting = useRef(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (submitting.current) return;

    submitting.current = true;

    setLoading(true);

    try {
      await register(username.trim(), password);
      setSuccess(true);
    } catch (err) {
      setError(
        err.message || "Unable to create your account. Please try again.",
      );
    } finally {
      submitting.current = false;
      setLoading(false);
    }
  }

  return (
    <main className={styles.page}>
      <div className={styles.backgroundGlow} />

      <header className={styles.header}>
        <Link to="/" className={styles.brand}>
          <span className={styles.brandIcon}>
            <Orbit size={23} />
          </span>
          <span>NOVA</span>
        </Link>

        <FadeButton to="/" className={styles.backButton}>
          <ArrowLeft size={16} />
          <span>Back to home</span>
        </FadeButton>
      </header>

      <section className={styles.container}>
        {success ? (
          <>
            <div className={styles.heading}>
              <div className={styles.icon}>
                <CheckCircle2 size={27} />
              </div>

              <h1>Account created</h1>
              <p>Your NOVA account is ready. You can now sign in.</p>
            </div>

            <button
              type="button"
              className={styles.submit}
              onClick={() => navigate("/login", { replace: true })}
            >
              <span>Continue to sign in</span>
              <ArrowRight size={18} />
            </button>

            <p className={styles.successNote}>
              Your account has been created. You are not signed in yet.
            </p>
          </>
        ) : (
          <>
            <div className={styles.heading}>
              <div className={styles.icon}>
                <UserPlus size={27} />
              </div>

              <h1>Create your account</h1>
              <p>Get started with your personal NOVA workspace.</p>
            </div>

            <form className={styles.form} onSubmit={handleSubmit}>
              <div className={styles.field}>
                <label htmlFor="username">Username</label>

                <div className={styles.inputWrapper}>
                  <UserRound size={18} />

                  <input
                    id="username"
                    type="text"
                    placeholder="Choose a username"
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                    autoComplete="username"
                    required
                    disabled={loading}
                  />
                </div>
              </div>

              <div className={styles.field}>
                <label htmlFor="password">Password</label>

                <div className={styles.inputWrapper}>
                  <LockKeyhole size={18} />

                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    placeholder="Create a password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    autoComplete="new-password"
                    required
                    disabled={loading}
                  />

                  <button
                    type="button"
                    className={styles.passwordToggle}
                    onClick={() => setShowPassword((value) => !value)}
                    aria-label={
                      showPassword ? "Hide password" : "Show password"
                    }
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </div>

              <div className={styles.field}>
                <label htmlFor="confirmPassword">Confirm password</label>

                <div className={styles.inputWrapper}>
                  <LockKeyhole size={18} />

                  <input
                    id="confirmPassword"
                    type={showConfirmPassword ? "text" : "password"}
                    placeholder="Confirm your password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    autoComplete="new-password"
                    required
                    disabled={loading}
                  />

                  <button
                    type="button"
                    className={styles.passwordToggle}
                    onClick={() => setShowConfirmPassword((value) => !value)}
                    aria-label={
                      showConfirmPassword ? "Hide password" : "Show password"
                    }
                  >
                    {showConfirmPassword ? (
                      <EyeOff size={18} />
                    ) : (
                      <Eye size={18} />
                    )}
                  </button>
                </div>
              </div>

              {error && <div className={styles.error}>{error}</div>}

              <HighlightButton type="submit" disabled={loading}>
                <span>
                  {loading ? "Creating account..." : "Create account"}
                </span>
                {!loading && <ArrowRight size={18} />}
              </HighlightButton>
            </form>

            <p className={styles.register}>
              Already have an account? <Link to="/login">Sign in</Link>
            </p>
          </>
        )}

        <div className={styles.divider}>
          <span />
          <p>YOUR DIGITAL WORLD, CONNECTED</p>
          <span />
        </div>
      </section>

      <footer className={styles.footer}>
        <span>© 2026 NOVA</span>
        <span>One Intelligence. Infinite Control.</span>
      </footer>
    </main>
  );
}
