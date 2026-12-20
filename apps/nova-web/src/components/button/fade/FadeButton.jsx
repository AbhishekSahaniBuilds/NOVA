import { Link } from "react-router-dom";
import styles from "./FadeButton.module.css";

export default function FadeButton({
  to,
  href,
  children,
  className = "",
  ...rest
}) {
  const combinedClassName = `${styles.button} ${className}`.trim();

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
