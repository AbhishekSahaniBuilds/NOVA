import { ArrowUpRight, Bot, History, Settings2 } from "lucide-react";
import { Link } from "react-router-dom";
import styles from "./QuickActionsWidget.module.css";

const actions = [
  {
    label: "New Session",
    description: "Start a new conversation with NOVA",
    path: "/chat",
    icon: Bot,
  },
  {
    label: "Conversation History",
    description: "Resume a previous session",
    path: "/conversations",
    icon: History,
  },
  {
    label: "Settings",
    description: "Manage your workspace",
    path: "/settings",
    icon: Settings2,
  },
];

export default function QuickActionsWidget() {
  return (
    <section className={styles.card}>
      <div className={styles.heading}>
        <div>
          <p className={styles.eyebrow}>GET THINGS DONE</p>
          <h2>Quick actions</h2>
        </div>
      </div>
      <div className={styles.actions}>
        {actions.map(({ label, description, path, icon: Icon }) => (
          <Link className={styles.action} to={path} key={label}>
            <span className={styles.icon}>
              <Icon size={18} />
            </span>
            <span className={styles.copy}>
              <strong>{label}</strong>
              <small>{description}</small>
            </span>
            <ArrowUpRight className={styles.arrow} size={16} />
          </Link>
        ))}
      </div>
    </section>
  );
}
