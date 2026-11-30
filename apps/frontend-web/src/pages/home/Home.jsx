import {
  ArrowDownToLine,
  ArrowRight,
  ArrowUpRight,
  Check,
  Code2,
  MessageSquare,
  Sparkles,
  Terminal,
  Workflow,
} from "lucide-react";
import { Link } from "react-router-dom";
import novaIcon from "../../../../../packages/brand-assets/icons/web/generated/32x32.png";
import FadeButton from "../../components/button/fade/FadeButton";
import HighlightButton from "../../components/button/highlight/HighlightButton";
import styles from "./Home.module.css";

const capabilities = [
  {
    icon: MessageSquare,
    title: "Think",
    description:
      "Explore ideas, ask questions, solve problems, and work through complex tasks.",
  },
  {
    icon: Workflow,
    title: "Connect",
    description:
      "Bring your conversations and digital workflows together in one workspace.",
  },
  {
    icon: Terminal,
    title: "Act",
    description:
      "Interact with supported applications through authorized desktop tools.",
  },
];

export default function Home() {
  return (
    <div className={styles.home}>
      <header className={styles.header}>
        <Link to="/" className={styles.brand} aria-label="NOVA home">
          <img className={styles.logo} src={novaIcon} alt="" />
          <span>NOVA</span>
        </Link>

        <nav className={styles.nav} aria-label="Primary">
          <Link to="/download">Download</Link>
          <a href="#about">About</a>
          <a href="#capabilities">Capabilities</a>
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

      <main>
        <section className={styles.hero}>
          <div className={styles.heroCenter}>
            <div className={styles.pill}>
              <Sparkles size={13} />
              Neural Omni Vector Assistant
            </div>

            <h1>
              One Intelligence.
              <br />
              <span>Infinite Control.</span>
            </h1>

            <p className={styles.heroSub}>
              NOVA is an intelligent assistant designed to help you think,
              connect, and get things done across your digital world
            </p>

            <div className={styles.heroActions}>
              <HighlightButton to="/dashboard" size="md">
                Launch Web Workspace <ArrowRight size={17} />
              </HighlightButton>

              <FadeButton to="/download">
                <ArrowDownToLine size={17} />
                Download Desktop
              </FadeButton>
            </div>
          </div>
        </section>

        <section id="capabilities" className={styles.bentoSection}>
          <div className={styles.sectionTop}>
            <div>
              <span className={styles.kicker}>Capabilities</span>
              <h2>More than a conversation</h2>
            </div>
          </div>

          <div className={styles.bentoGrid}>
            {capabilities.map(({ icon: Icon, title, description }) => (
              <article className={styles.bentoCard} key={title}>
                <div className={styles.cardIcon}>
                  <Icon size={20} />
                </div>
                <h3>{title}</h3>
                <p>{description}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="about" className={styles.ctaBanner}>
          <div>
            <span className={styles.kicker}>
              Open Source · Built with purpose
            </span>
            <h2>Meet NOVA</h2>
            <p>
              Neural Omni Vector Assistant — an open-source project built to
              make digital work simpler, more connected, and more capable.
            </p>
          </div>

          <div className={styles.ctaLinks}>
            <FadeButton
              href="https://github.com/AbhishekSahaniBuilds/NOVA"
              target="_blank"
              rel="noopener noreferrer"
            >
              <Code2 size={16} />
              GitHub Repository
              <ArrowUpRight size={15} />
            </FadeButton>

            <FadeButton
              href="https://abhisheksahaniabuilds.github.io/Doc-Stack/projects/NOVA"
              target="_blank"
              rel="noopener noreferrer"
            >
              Documentation
              <ArrowUpRight size={15} />
            </FadeButton>
          </div>
        </section>
      </main>

      <footer className={styles.footer}>
        <span>© NOVA · Neural Omni Vector Assistant</span>
        <span>One Intelligence. Infinite Control.</span>
        <span className={styles.footerStatus}>
          <Check size={14} /> Version 1 · Active Development
        </span>
      </footer>
    </div>
  );
}
