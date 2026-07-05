export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

/** localStorage keys. Namespaced to avoid collisions with other apps. */
export const STORAGE_KEYS = {
  accessToken: "campusos_access_token",
  refreshToken: "campusos_refresh_token",
  theme: "campusos-theme",
} as const;

export const ROUTES = {
  login: "/login",
  register: "/register",
  dashboard: "/dashboard",
} as const;
