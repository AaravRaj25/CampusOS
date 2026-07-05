import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { toast } from "sonner";
import { authApi } from "@/api/auth.api";
import {
  clearTokens,
  normalizeError,
  registerSessionExpiredHandler,
  setTokens,
} from "@/lib/axios";
import { STORAGE_KEYS } from "@/lib/constants";
import type { LoginPayload, RegisterPayload } from "@/types/auth";
import type { User } from "@/types/user";

interface AuthContextValue {
  user: User | null;
  /** True while the initial session hydration (checking for an existing token) is in flight. */
  isInitializing: boolean;
  isAuthenticated: boolean;
  login: (payload: LoginPayload) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | undefined>(
  undefined,
);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isInitializing, setIsInitializing] = useState(true);

  const handleSessionExpired = useCallback(() => {
    setUser(null);
    toast.error("Your session has expired. Please sign in again.");
  }, []);

  useEffect(() => {
    registerSessionExpiredHandler(handleSessionExpired);
  }, [handleSessionExpired]);

  // On first load, if an access token exists, hydrate the current user.
  useEffect(() => {
    const hasToken = Boolean(localStorage.getItem(STORAGE_KEYS.accessToken));
    if (!hasToken) {
      setIsInitializing(false);
      return;
    }

    authApi
      .me()
      .then(setUser)
      .catch(() => {
        clearTokens();
        setUser(null);
      })
      .finally(() => setIsInitializing(false));
  }, []);

  const login = useCallback(async (payload: LoginPayload) => {
    try {
      const res = await authApi.login(payload);
      setTokens(res.access_token, res.refresh_token);
      setUser(res.user);
    } catch (error) {
      throw normalizeError(error);
    }
  }, []);

  const register = useCallback(async (payload: RegisterPayload) => {
    try {
      const res = await authApi.register(payload);
      setTokens(res.access_token, res.refresh_token);
      setUser(res.user);
    } catch (error) {
      throw normalizeError(error);
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Even if the server call fails, clear the local session.
    } finally {
      clearTokens();
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({
      user,
      isInitializing,
      isAuthenticated: user !== null,
      login,
      register,
      logout,
    }),
    [user, isInitializing, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
