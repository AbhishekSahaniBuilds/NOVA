import { ArrowUpRight, CheckCircle2, Monitor } from "lucide-react";
import styles from "./Download.module.css";

const plannedFeatures = [
  "Automate your desktop with powerful AI-driven tools.",
  "Manage and control your PC using natural language.",
  "Extensive control and customization over every part of NOVA.",
  "Advanced system integrations and device connectivity.",
  "Voice interaction for hands-free assistance.",
  "Flexible AI models and provider integrations.",
];

export default function Download() {
  return (
    <main className={styles.page}>
      <div className={styles.backgroundGlow} aria-hidden="true" />
      <div className={styles.gridPattern} aria-hidden="true" />

      <div className={styles.content}>
        <section className={styles.hero}>
          <div className={styles.visual} aria-hidden="true">
            <div className={`${styles.orbit} ${styles.orbitOuter}`} />
            <div className={`${styles.orbit} ${styles.orbitMiddle}`} />
            <div className={`${styles.orbit} ${styles.orbitInner}`} />
            <div className={styles.visualCore}>
              <Monitor size={48} strokeWidth={1.25} />
              <span className={styles.coreDot} />
            </div>
            <span className={`${styles.orbitNode} ${styles.nodeTop}`} />
            <span className={`${styles.orbitNode} ${styles.nodeRight}`} />
            <span className={`${styles.orbitNode} ${styles.nodeBottom}`} />
          </div>

          <div className={styles.eyebrow}>
            <span className={styles.statusDot} />
            <span>THE NEXT CHAPTER</span>
          </div>

          <h1 className={styles.title}>
            NOVA Desktop
            <span>
              Coming Soon<span className={styles.period}>.</span>
            </span>
          </h1>

          <p className={styles.description}>
            Your digital world is getting a home on desktop. A dedicated NOVA
            experience is in development.
          </p>

          <div className={styles.availability}>
            <span className={styles.availabilityIcon}>
              <CheckCircle2 size={16} />
            </span>
            <span>Currently in development</span>
          </div>

          <div className={styles.platforms}>
            <span className={styles.platformLabel}>PLANNED PLATFORM</span>
            <span className={styles.platformItem}>
              <Monitor size={15} />
              Desktop
            </span>
          </div>
        </section>

        <section className={styles.details}>
          <div className={styles.detailsHeading}>
            <span className={styles.detailsEyebrow}>WHAT'S AHEAD</span>
            <h2>A more connected NOVA.</h2>
          </div>
          <ul className={styles.featureList}>
            {plannedFeatures.map((feature) => (
              <li key={feature}>
                <span className={styles.featureMark}>
                  <ArrowUpRight size={14} />
                </span>
                {feature}
              </li>
            ))}
          </ul>
        </section>

        <footer className={styles.footer}>
          <span>One Intelligence. Infinite Control.</span>
          <span className={styles.footerRight}>
            NOVA DESKTOP · IN DEVELOPMENT
          </span>
        </footer>
      </div>
    </main>
  );
}
