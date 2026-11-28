import { AlertCircle, ArrowRight, Orbit } from "lucide-react";
import { useEffect, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { checkSession } from "../services/authService.js";
import styles from "./ProtectedRoute.module.css";

export default function ProtectedRoute() {
  const location = useLocation();
  const [status, setStatus] = useState("loading");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    let active = true;

    async function verifySession() {
      setStatus("loading");

      try {
        const user = await checkSession();

        if (active) {
          setStatus(user ? "authenticated" : "guest");
        }
      } catch (error) {
        console.error("Session verification failed:", error);

        if (active) {
          setStatus("error");
        }
      }
    }

    verifySession();

    return () => {
      active = false;
    };
  }, [retry]);

  if (status === "authenticated") {
    return <Outlet />;
  }

  if (status === "guest") {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  const hasError = status === "error";

  return (
    <main className={styles.page}>
      <div className={styles.glow} aria-hidden="true" />

      <section
        className={styles.panel}
        role={hasError ? "alert" : "status"}
        aria-live="polite"
        aria-busy={!hasError}
      >
        <div className={styles.visual} aria-hidden="true">
          {!hasError && (
            <>
              <span className={styles.orbitRing} />
              <span className={styles.innerRing} />
            </>
          )}

          <div className={styles.icon}>
            {hasError ? <AlertCircle size={28} /> : <Orbit size={30} />}
          </div>
        </div>

        <span className={styles.brand}>NOVA</span>

        <h1 className={styles.title}>
          {hasError ? "Session unavailable" : "Preparing your workspace"}
        </h1>

        <p className={styles.description}>
          {hasError
            ? "We couldn't verify your session. Check your connection and try again."
            : "Verifying your session and connecting to your workspace."}
        </p>

        {hasError ? (
          <button
            type="button"
            className={styles.retryButton}
            onClick={() => setRetry((value) => value + 1)}
          >
            Try again
            <ArrowRight size={16} />
          </button>
        ) : (
          <div className={styles.progress} aria-hidden="true">
            <span />
          </div>
        )}
      </section>
    </main>
  );
}
