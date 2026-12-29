import {
  Clock,
  LayoutDashboard,
  MessageSquare,
  MessagesSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  UserRound,
  X,
} from "lucide-react";
import { useEffect, useState, useSyncExternalStore } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import novaIcon from "../../../../../packages/brand-assets/icons/web/generated/32x32.png";
import { UserSettingsProvider } from "../../contexts/UserSettingsContext.jsx";
import { getCachedUser } from "../../services/authService.js";
import styles from "./MainLayout.module.css";

const MOBILE_QUERY = "(max-width: 768px)";

function subscribeToLastChat(callback) {
  window.addEventListener("storage", callback);
  window.addEventListener("nova:last-chat-changed", callback);

  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener("nova:last-chat-changed", callback);
  };
}

function getLastChatSnapshot() {
  const storedLastChat = localStorage.getItem("lastChat");
  return storedLastChat && storedLastChat !== "null" ? storedLastChat : null;
}

function getLastChatServerSnapshot() {
  return null;
}

function getNavigation(lastChat) {
  return [
    {
      label: "Dashboard",
      path: "/dashboard",
      icon: LayoutDashboard,
    },
    {
      label: "Chat",
      path: "/chat",
      icon: MessageSquare,
    },
    ...(lastChat
      ? [
          {
            label: "Continue Chat",
            path: `/chat/${encodeURIComponent(lastChat)}`,
            icon: Clock,
          },
        ]
      : []),
    {
      label: "Conversations",
      path: "/conversations",
      icon: MessagesSquare,
    },
  ];
}

const pageTitles = {
  "/": "Chat",
  "/dashboard": "Dashboard",
  "/conversations": "Conversations",
  "/control": "Control",
  "/settings": "Settings",
};

function getPageTitle(normalizedPath) {
  if (pageTitles[normalizedPath]) {
    return pageTitles[normalizedPath];
  }

  if (normalizedPath.startsWith("/chat/")) {
    return "Chat";
  }

  return (
    normalizedPath
      .split("/")
      .filter(Boolean)
      .at(-1)
      ?.replace(/-/g, " ")
      .replace(/\b\w/g, (character) => character.toUpperCase()) || "Dashboard"
  );
}

function MainLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [isMobile, setIsMobile] = useState(() =>
    typeof window !== "undefined"
      ? window.matchMedia(MOBILE_QUERY).matches
      : false,
  );
  const [mobileOpen, setMobileOpen] = useState(false);
  const lastChat = useSyncExternalStore(
    subscribeToLastChat,
    getLastChatSnapshot,
    getLastChatServerSnapshot,
  );

  const { pathname } = useLocation();

  useEffect(() => {
    const mediaQuery = window.matchMedia(MOBILE_QUERY);

    const handleChange = (event) => {
      setIsMobile(event.matches);

      if (!event.matches) {
        setMobileOpen(false);
      }
    };

    mediaQuery.addEventListener("change", handleChange);

    return () => mediaQuery.removeEventListener("change", handleChange);
  }, []);

  useEffect(() => {
    if (!mobileOpen) return undefined;

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setMobileOpen(false);
      }
    };

    window.addEventListener("keydown", handleKeyDown);

    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [mobileOpen]);

  const toggleSidebar = () => {
    if (isMobile) {
      setMobileOpen((previous) => !previous);
      return;
    }

    setCollapsed((previous) => !previous);
  };

  const isSidebarOpen = isMobile ? mobileOpen : !collapsed;
  const isDesktopCollapsed = !isMobile && collapsed;

  const getLinkClass = (isActive, extraClass = "") =>
    [styles.navLink, extraClass, isActive ? styles.active : ""]
      .filter(Boolean)
      .join(" ");

  const normalizedPath =
    pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;

  const title = getPageTitle(normalizedPath);
  const navigation = getNavigation(lastChat);

  const user = getCachedUser();

  return (
    <UserSettingsProvider>
      <div className={styles.appLayout}>
        <aside
          className={[
            styles.sidebar,
            isDesktopCollapsed ? styles.collapsed : "",
            mobileOpen ? styles.mobileOpen : "",
          ]
            .filter(Boolean)
            .join(" ")}
          aria-label="Main sidebar"
          aria-hidden={isMobile ? !mobileOpen : undefined}
          inert={isMobile && !mobileOpen ? true : undefined}
        >
          <div className={styles.brandHeader}>
            <div className={styles.brand}>
              <Link
                to="/home"
                onClick={() => {
                  if (isMobile) setMobileOpen(false);
                }}
              >
                {" "}
                <img className={styles.logo} src={novaIcon} alt="NOVA" />
              </Link>
              <span className={styles.brandName}>NOVA</span>
            </div>

            {isMobile && (
              <button
                type="button"
                className={styles.mobileClose}
                onClick={() => setMobileOpen(false)}
                aria-label="Close sidebar"
              >
                <X size={18} strokeWidth={1.8} />
              </button>
            )}
          </div>

          <div className={styles.content}>
            <section className={styles.section}>
              <span className={styles.sectionLabel}>WORKSPACE</span>

              <nav
                className={styles.navigation}
                aria-label="Workspace navigation"
              >
                {navigation.map(({ label, path, icon: Icon }) => (
                  <NavLink
                    key={path}
                    to={path}
                    end={path === "/dashboard"}
                    title={isDesktopCollapsed ? label : undefined}
                    onClick={() => {
                      if (isMobile) setMobileOpen(false);
                    }}
                    className={({ isActive }) => getLinkClass(isActive)}
                  >
                    <Icon size={19} strokeWidth={1.8} />
                    <span className={styles.navLabel}>{label}</span>
                  </NavLink>
                ))}
              </nav>
            </section>
          </div>

          <footer className={styles.footer}>
            <NavLink
              to="/settings"
              title={isDesktopCollapsed ? "Settings" : undefined}
              onClick={() => {
                if (isMobile) setMobileOpen(false);
              }}
              className={({ isActive }) =>
                getLinkClass(isActive, styles.settingsLink)
              }
            >
              <Settings size={19} strokeWidth={1.8} />
              <span className={styles.navLabel}>Settings</span>
            </NavLink>

            <div className={styles.divider} />

            <div className={styles.profile}>
              <div className={styles.avatar}>
                <UserRound size={19} strokeWidth={1.8} />
              </div>

              <div className={styles.profileInfo}>
                <span className={styles.profileName}>
                  {user?.username ?? ""}
                </span>
                <span className={styles.profileDescription}>
                  Personal workspace
                </span>
              </div>
            </div>
          </footer>
        </aside>

        {isMobile && (
          <div
            className={[
              styles.sidebarBackdrop,
              mobileOpen ? styles.visible : "",
            ]
              .filter(Boolean)
              .join(" ")}
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
        )}

        <div className={styles.mainArea}>
          <header className={styles.header}>
            <div className={styles.left}>
              <button
                type="button"
                className={styles.sidebarToggle}
                onClick={toggleSidebar}
                aria-label={isSidebarOpen ? "Close sidebar" : "Open sidebar"}
                aria-expanded={isSidebarOpen}
                title={isSidebarOpen ? "Close sidebar" : "Open sidebar"}
              >
                {isSidebarOpen ? (
                  <PanelLeftClose size={19} strokeWidth={1.8} />
                ) : (
                  <PanelLeftOpen size={19} strokeWidth={1.8} />
                )}
              </button>

              <div className={styles.heading}>
                <span className={styles.eyebrow}>NOVA</span>
                <h1 className={styles.title}>{title}</h1>
              </div>
            </div>
          </header>

          <main className={styles.mainContent}>
            <Outlet />
          </main>
        </div>
      </div>
    </UserSettingsProvider>
  );
}

export default MainLayout;
