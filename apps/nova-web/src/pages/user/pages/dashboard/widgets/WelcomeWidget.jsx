import { ArrowUpRight, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import novaIcon from "../../../../../../../../packages/brand-assets/icons/web/generated/32x32.png";
import styles from "./WelcomeWidget.module.css";

export default function WelcomeWidget({ username = "" }) {
  return (
    <section className={styles.card}>
      <div className={styles.content}>
        <div className={styles.label}>
          <Sparkles size={15} />
          <span>NOVA WORKSPACE</span>
        </div>
        <h1>
          {username
            ? `Good to have you here, ${username}.`
            : "Your workspace, connected."}
        </h1>
        <p>
          Your tools, conversations, and workflows come together here. Pick up
          where you left off or start something new.
        </p>
        <Link className={styles.link} to="/chat">
          Pick a conversation <ArrowUpRight size={16} />
        </Link>
      </div>
      <div className={styles.visual} aria-hidden="true">
        <div className={styles.orbitOuter} />
        <div className={styles.orbitInner} />
        <div className={styles.core}>
          <img className={styles.logo} src={novaIcon} alt="NOVA" />
        </div>
      </div>
    </section>
  );
}
