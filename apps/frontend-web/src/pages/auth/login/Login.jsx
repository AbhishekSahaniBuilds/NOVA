import {
  ArrowLeft,
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  Orbit,
  UserRound,
} from "lucide-react";
import { useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { login } from "../../../services/authService.js";
import styles from "./Login.module.css";

import FadeButton from "../../../components/button/fade/FadeButton.jsx";
import HighlightButton from "../../../components/button/highlight/HighlightButton.jsx";

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const submitting = useRef(false);

  async function handleSubmit(event) {
    event.preventDefault();
    if (submitting.current) return;

    submitting.current = true;
    setError("");
    setLoading(true);

    try {
      await login(username.trim(), password);

      const destination = location.state?.from || "/dashboard";

      navigate(
        typeof destination === "string"
          ? destination
          : destination.pathname || "/dashboard",
        { replace: true },
      );
    } catch (err) {
      setError(err.message || "Unable to sign in. Please try again.");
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

        <FadeButton to="/">
          <ArrowLeft size={16} />
          <span>Back to home</span>
        </FadeButton>
      </header>

      <section className={styles.container}>
        <div className={styles.heading}>
          <div className={styles.icon}>
            <Orbit size={27} />
          </div>

          <h1>Welcome back</h1>
          <p>Sign in to continue to your workspace.</p>
        </div>

        <form className={styles.form} onSubmit={handleSubmit}>
          <div className={styles.field}>
            <label htmlFor="username">Username</label>

            <div className={styles.inputWrapper}>
              <UserRound size={18} />
              <input
                id="username"
                type="text"
                placeholder="Enter your username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="username"
                required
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
                placeholder="Enter your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                required
              />

              <button
                type="button"
                className={styles.passwordToggle}
                onClick={() => setShowPassword((value) => !value)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          {error && <div className={styles.error}>{error}</div>}

          <HighlightButton type="submit" disabled={loading}>
            <span>{loading ? "Signing in..." : "Sign in"}</span>
            {!loading && <ArrowRight size={18} />}
          </HighlightButton>
        </form>

        <p className={styles.register}>
          Don't have an account? <Link to="/register">Create one</Link>
        </p>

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
