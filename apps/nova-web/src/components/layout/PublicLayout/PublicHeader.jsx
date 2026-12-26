import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";

import novaIcon from "../../../../../../packages/brand-assets/icons/web/generated/32x32.png";
import HighlightButton from "../../button/highlight/HighlightButton.jsx";
import styles from "./PublicLayout.module.css";

export default function PublicHeader() {
  return (
    <header className={styles.header}>
      <Link to="/" className={styles.brand} aria-label="NOVA home">
        <img className={styles.logo} src={novaIcon} alt="" />
        <span>NOVA</span>
      </Link>

      <nav className={styles.nav} aria-label="Primary">
        <Link to="/">Home</Link>
        <Link to="/download">Download</Link>
        <Link to="/dashboard">Dashboard</Link>
      </nav>

      <div className={styles.headerActions}>
        <Link to="/login" className={styles.loginLink}>
          Log in
        </Link>
        <HighlightButton to="/register" size="sm">
          Get started <ArrowRight size={14} />
        </HighlightButton>
      </div>
    </header>
  );
}
