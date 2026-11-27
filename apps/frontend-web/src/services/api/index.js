import { API_VERSION } from "./config";
import { checkAPIHealth } from "./routes/health";

const SUPPORTED_VERSIONS = ["v1"];

let initializationPromise = null;

export function initializeAPI() {
  if (initializationPromise) {
    return initializationPromise;
  }

  initializationPromise = (async () => {
    if (!SUPPORTED_VERSIONS.includes(API_VERSION)) {
      throw new Error(`Unsupported API version: ${API_VERSION}`);
    }

    let health;

    try {
      health = await checkAPIHealth();
    } catch (error) {
      throw new Error(`Backend health check request failed: ${error.message}`, {
        cause: error,
      });
    }

    if (!health || health.status !== "ok") {
      throw new Error(
        `Backend health check failed. Received status: ${health?.status ?? "Invalid response"}`,
      );
    }

    if (health.version !== API_VERSION) {
      throw new Error(
        `API version mismatch. Frontend: ${API_VERSION}, Backend: ${health.version ?? "Unknown"}`,
      );
    }

    return {
      initialized: true,
      version: API_VERSION,
      health,
    };
  })().catch((error) => {
    initializationPromise = null;

    console.error("NOVA API initialization failed:", error);

    throw error;
  });

  return initializationPromise;
}
