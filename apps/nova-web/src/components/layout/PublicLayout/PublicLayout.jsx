import { Outlet } from "react-router-dom";

import PublicHeader from "./PublicHeader.jsx";
import styles from "./PublicLayout.module.css";

export default function PublicLayout() {
  return (
    <div className={styles.layout}>
      <PublicHeader />
      <main className={styles.main}>
        <Outlet />
      </main>
    </div>
  );
}
