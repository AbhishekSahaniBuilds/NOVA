import { ArrowUpRight, MonitorCog } from "lucide-react";

import HighlightButton from "../../../../../components/button/highlight/HighlightButton.jsx";
import styles from "./DownloadWidget.module.css";

export default function DownloadWidget() {
  return (
    <section className={styles.card} aria-labelledby="nova-widget-heading">
      <span className={styles.icon} aria-hidden="true">
        <MonitorCog size={19} />
      </span>
      <div className={styles.content}>
        <p className={styles.eyebrow}>NOVA Desktop Automation</p>
        <h2 id="nova-widget-heading">Streamline your desktop workflows</h2>
        <p>
          Delegate everyday system tasks directly to NOVA. Launch applications,
          organize directories, and create or remove files automatically using
          clear, natural instructions.
        </p>
      </div>
      <HighlightButton to="/download" className={styles.link}>
        Download NOVA Desktop <ArrowUpRight size={16} />
      </HighlightButton>
    </section>
  );
}
