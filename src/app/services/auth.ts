/**
 * auth.ts
 * Auth service — all user identity operations go through the backend.
 *
 * Console logging:
 *   [auth] operation... (start)
 *   [auth] ✓ result     (success - minimal)
 *   [auth] ✗ reason     (failure)
 */
import api from "./api";

export interface UserStats {
  total_images: number;
  models_trained: number;
  corrections_made: number;
}

export interface User {
  username: string;
  createdAt: string;
  stats: {
    totalImages: number;
    modelsTrained: number;
    correctionsMade: number;
  };
}

const CURRENT_USER_KEY = "currentUser";

// ── Internal: map backend snake_case → frontend camelCase ──────────────────
function mapUser(raw: { username: string; created_at: string; stats: UserStats }): User {
  return {
    username: raw.username,
    createdAt: raw.created_at,
    stats: {
      totalImages: raw.stats.total_images,
      modelsTrained: raw.stats.models_trained,
      correctionsMade: raw.stats.corrections_made,
    },
  };
}

export const authService = {
  // Login or auto-create user by username
  async loginOrCreate(username: string): Promise<User> {
    username = username.trim();
    console.log(`[auth] logging in as "${username}"...`);

    const { data } = await api.post("/auth/login", { username });
    const user = mapUser(data);

    localStorage.setItem(CURRENT_USER_KEY, username);
    console.log(`[auth] ✓ session started for "${username}"`);
    return user;
  },

  // Get currently logged-in user from backend (refreshes stats)
  async getCurrentUser(): Promise<User | null> {
    const username = localStorage.getItem(CURRENT_USER_KEY);
    if (!username) return null;

    try {
      console.log(`[auth] refreshing user "${username}"...`);
      const { data } = await api.post("/auth/login", { username });
      return mapUser(data);
    } catch (e) {
      console.error("[auth] ✗ failed to refresh user, clearing session");
      localStorage.removeItem(CURRENT_USER_KEY);
      return null;
    }
  },

  // Synchronous cached read — for components that don't need fresh stats
  getCurrentUsername(): string | null {
    return localStorage.getItem(CURRENT_USER_KEY);
  },

  logout(): void {
    console.log("[auth] logging out");
    localStorage.removeItem(CURRENT_USER_KEY);
  },
};
