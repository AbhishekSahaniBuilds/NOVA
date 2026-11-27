import { Link } from "react-router-dom";
import styles from "./HighlightButton.module.css";

export default function HighlightButton({
  to,
  href,
  children,
  size = "md",
  className = "",
  ...rest
}) {
  const combinedClassName =
    `${styles.button} ${styles[size]} ${className}`.trim();

  if (to) {
    return (
      <Link to={to} className={combinedClassName} {...rest}>
        {children}
      </Link>
    );
  }

  if (href) {
    return (
      <a href={href} className={combinedClassName} {...rest}>
        {children}
      </a>
    );
  }

  return (
    <button type="button" className={combinedClassName} {...rest}>
      {children}
    </button>
  );
}
