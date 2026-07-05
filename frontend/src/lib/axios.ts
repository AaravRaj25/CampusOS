import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import { API_BASE_URL, STORAGE_KEYS } from "./constants";
import type { ApiError, RefreshResponse } from "@/types/auth";

/** Requests that should never carry an auth header or trigger a refresh. */
const PUBLIC_PATHS = ["/auth/login", "/auth/register", "/auth/refresh"];

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
  timeout: 15000,
});

function getAccessToken(): string | null {
  return localStorage.getItem(STORAGE_KEYS.accessToken);
}

function getRefreshToken(): string | null {
  return localStorage.getItem(STORAGE_KEYS.refreshToken);
}

export function setTokens(accessToken: string, refreshToken: string): void {
  localStorage.setItem(STORAGE_KEYS.accessToken, accessToken);
  localStorage.setItem(STORAGE_KEYS.refreshToken, refreshToken);
}

export function clearTokens(): void {
  localStorage.removeItem(STORAGE_KEYS.accessToken);
  localStorage.removeItem(STORAGE_KEYS.refreshToken);
}

// Attach the bearer token to every request except public auth endpoints.
apiClient.interceptors.request.use((config) => {
  const isPublic = PUBLIC_PATHS.some((path) => config.url?.includes(path));
  if (!isPublic) {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// --- 401 handling with a single in-flight refresh, queueing concurrent requests ---

type QueuedRequest = {
  resolve: (token: string) => void;
  reject: (error: unknown) => void;
};

let isRefreshing = false;
let refreshQueue: QueuedRequest[] = [];

function resolveQueue(token: string) {
  refreshQueue.forEach(({ resolve }) => resolve(token));
  refreshQueue = [];
}

function rejectQueue(error: unknown) {
  refreshQueue.forEach(({ reject }) => reject(error));
  refreshQueue = [];
}

/** Callback invoked when a refresh fails and the session must end. */
let onSessionExpired: (() => void) | null = null;
export function registerSessionExpiredHandler(handler: () => void) {
  onSessionExpired = handler;
}

async function refreshAccessToken(): Promise<string> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) throw new Error("No refresh token available");

  const { data } = await axios.post<RefreshResponse>(
    `${API_BASE_URL}/auth/refresh`,
    { refresh_token: refreshToken },
  );
  setTokens(data.access_token, data.refresh_token);
  return data.access_token;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;

    const status = error.response?.status;
    const isPublic = PUBLIC_PATHS.some((path) =>
      originalRequest?.url?.includes(path),
    );

    if (status === 401 && originalRequest && !originalRequest._retry && !isPublic) {
      if (!getRefreshToken()) {
        clearTokens();
        onSessionExpired?.();
        return Promise.reject(normalizeError(error));
      }

      if (isRefreshing) {
        // Queue this request until the in-flight refresh resolves.
        return new Promise((resolve, reject) => {
          refreshQueue.push({
            resolve: (token: string) => {
              originalRequest._retry = true;
              originalRequest.headers.Authorization = `Bearer ${token}`;
              resolve(apiClient(originalRequest));
            },
            reject,
          });
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const newToken = await refreshAccessToken();
        resolveQueue(newToken);
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        rejectQueue(refreshError);
        clearTokens();
        onSessionExpired?.();
        return Promise.reject(normalizeError(error));
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(normalizeError(error));
  },
);

/** Converts any Axios error into a predictable shape the UI can render. */
export function normalizeError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? 0;
    const body = error.response?.data as
      | { message?: string; detail?: string | { msg: string; loc: string[] }[] }
      | undefined;

    if (Array.isArray(body?.detail)) {
      const fieldErrors: Record<string, string> = {};
      body.detail.forEach((item) => {
        const field = item.loc?.[item.loc.length - 1];
        if (field) fieldErrors[field] = item.msg;
      });
      return {
        status,
        message: "Please correct the highlighted fields.",
        fieldErrors,
      };
    }

    const message =
      (typeof body?.detail === "string" ? body.detail : undefined) ??
      body?.message ??
      (status === 0
        ? "Unable to reach the server. Check your connection."
        : status === 401
          ? "Your session has expired. Please sign in again."
          : status === 403
            ? "You don't have permission to do that."
            : status === 404
              ? "The requested resource was not found."
              : status >= 500
                ? "Something went wrong on our end. Please try again."
                : "Something went wrong. Please try again.");

    return { status, message };
  }

  return { status: 0, message: "An unexpected error occurred." };
}
