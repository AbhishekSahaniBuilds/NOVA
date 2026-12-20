import { getCachedUser } from "../../../../services/authService.js";
import styles from "./Dashboard.module.css";
import DownloadWidget from "./widgets/DownloadWidget";
import QuickActionsWidget from "./widgets/QuickActionsWidget";
import WelcomeWidget from "./widgets/WelcomeWidget";
import WorkspaceWidget from "./widgets/WorkspaceWidget";

export default function Dashboard() {
  const user = getCachedUser();

  return (
    <main className={styles.dashboard}>
      <section className={styles.widgetGrid}>
        <div className={styles.welcome}>
          <WelcomeWidget username={user?.username ?? ""} />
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
