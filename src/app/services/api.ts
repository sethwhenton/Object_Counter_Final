/**
 * api.ts
 * Base axios client — all services import from here.
 *
 * Base URL reads from the VITE_API_URL env var with a sensible default
 * so we can change it without touching service files.
 */
import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 60_000,   // 60 s — model inference can be slow
  headers: {
    Accept: "application/json",
  },
});

// ── Request logger ──────────────────────────────────────────────────────────
api.interceptors.request.use((config) => {
  console.log(`[API] → ${config.method?.toUpperCase()} ${config.url}`);
  return config;
});

// ── Response logger ─────────────────────────────────────────────────────────
api.interceptors.response.use(
  (response) => {
    console.log(`[API] ✓ ${response.status} ${response.config.url}`);
    return response;
  },
  (error) => {
    const status = error.response?.status ?? "ERR";
    const url = error.config?.url ?? "unknown";
    const msg = error.response?.data?.detail ?? error.message;
    console.error(`[API] ✗ ${status} ${url} — ${msg}`);
    return Promise.reject(error);
  }
);

export default api;
