import {
  ArrowUpRight,
  Database,
  Download,
  FolderKanban,
  MessageSquare,
  Settings,
} from "lucide-react";
import { Link } from "react-router-dom";
import styles from "./WorkspaceWidget.module.css";

const destinations = [
  {
    label: "New Chat",
    description: "Create a new Chat",
    path: "/chat",
    icon: MessageSquare,
  },
  {
    label: "Conversations",
    description: "Continue working with old Chats",
    path: "/conversations",
    icon: Database,
  },
  {
    label: "Download",
    description: "Get NOVA Desktop for automation",
    path: "/download",
    icon: Download,
  },
  {
    label: "Settings",
    description: "Manage your workflow",
    path: "/settings",
    icon: Settings,
  },
];

export default function WorkspaceWidget() {
  return (
    <section className={styles.card}>
      <div className={styles.header}>
        <div>
          <p className={styles.eyebrow}>YOUR DIGITAL SPACE</p>
          <h2>Workspace</h2>
        </div>
        <span className={styles.headerIcon}>
          <FolderKanban size={18} />
        </span>
      </div>
      <p className={styles.description}>
        Jump back into the areas where you get things done.
      </p>
      <div className={styles.destinations}>
        {destinations.map(({ label, description, path, icon: Icon }) => (
          <Link to={path} className={styles.destination} key={label}>
            <span className={styles.icon}>
              <Icon size={17} />
            </span>
            <span className={styles.copy}>
              <strong>{label}</strong>
              <small>{description}</small>
            </span>
            <ArrowUpRight size={15} className={styles.arrow} />
          </Link>
        ))}
      </div>
    </section>
  );
}
