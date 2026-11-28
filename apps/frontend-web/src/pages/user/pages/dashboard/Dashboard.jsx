import { useEffect, useState } from "react";
import { getCurrentUser } from "../../../../services/authService.js";
import styles from "./Dashboard.module.css";
import DownloadWidget from "./widgets/DownloadWidget";
import QuickActionsWidget from "./widgets/QuickActionsWidget";
import WelcomeWidget from "./widgets/WelcomeWidget";
import WorkspaceWidget from "./widgets/WorkspaceWidget";

export default function Dashboard() {
  const [username, setUsername] = useState("");

  useEffect(() => {
    let active = true;

    async function loadUser() {
      try {
        const user = await getCurrentUser();

        if (active) {
          setUsername(user?.username || "");
        }
      } catch {
        if (active) {
          setUsername("");
        }
      }
    }

    loadUser();

    return () => {
      active = false;
    };
  }, []);

  return (
    <main className={styles.dashboard}>
      <section className={styles.widgetGrid}>
        <div className={styles.welcome}>
          <WelcomeWidget username={username} />
        </div>

        <div className={styles.quickActions}>
          <QuickActionsWidget />
        </div>

        <div className={styles.workspace}>
          <WorkspaceWidget />
        </div>

        <div className={styles.tips}>
          <DownloadWidget />
        </div>
      </section>
    </main>
  );
}
