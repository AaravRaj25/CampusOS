import { apiClient } from "@/lib/axios";
import type {
  AuthTokenResponse,
  LoginPayload,
  RegisterPayload,
} from "@/types/auth";
import type { User } from "@/types/user";

export const authApi = {
  login: async (payload: LoginPayload): Promise<AuthTokenResponse> => {
    const { data } = await apiClient.post<AuthTokenResponse>(
      "/auth/login",
      payload,
    );
    return data;
  },

  register: async (payload: RegisterPayload): Promise<AuthTokenResponse> => {
    const { data } = await apiClient.post<AuthTokenResponse>(
      "/auth/register",
      payload,
    );
    return data;
  },

  me: async (): Promise<User> => {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },

  logout: async (): Promise<void> => {
    await apiClient.post("/auth/logout");
  },
};
