import { createRoot } from "react-dom/client";

import favicon16 from "../../../packages/brand-assets/icons/web/generated/16x16.png";
import favicon32 from "../../../packages/brand-assets/icons/web/generated/32x32.png";
import appleTouchIcon from "../../../packages/brand-assets/icons/web/generated/apple-touch-icon.png";

import "../../../packages/brand-assets/styles/fonts.css";
import App from "./app/App.jsx";
import { initializeAPI } from "./services/api/index.js";
import "./styles/index.css";
import "./styles/theme.css";

const icons = [
  {
    id: "favicon-32",
    rel: "icon",
    type: "image/png",
    sizes: "32x32",
    href: favicon32,
  },
  {
    id: "favicon-16",
    rel: "icon",
    type: "image/png",
    sizes: "16x16",
    href: favicon16,
  },
  {
    id: "apple-touch-icon",
    rel: "apple-touch-icon",
    type: "image/png",
    sizes: "180x180",
    href: appleTouchIcon,
  },
];

icons.forEach(({ id, rel, type, sizes, href }) => {
  let link = document.getElementById(id);

  if (!link) {
    link = document.createElement("link");
    link.id = id;
    document.head.appendChild(link);
  }

  link.rel = rel;
  link.type = type;
  link.sizes = sizes;
  link.href = href;
});

const root = createRoot(document.getElementById("root"));

async function startApplication() {
  try {
    await initializeAPI();
    root.render(<App />);
  } catch (error) {
    console.error("NOVA initialization failed:", error);

    root.render(
      <main>
        <h1>Unable to start NOVA</h1>
        <p>
          We could not connect to NOVA Server. Please check your connection and
          try again.
        </p>
        <button onClick={() => window.location.reload()}>Retry</button>
      </main>,
    );
  }
}

startApplication();
