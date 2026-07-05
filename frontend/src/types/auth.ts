import type { User } from "./user";

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
}

/** Shape returned by POST /auth/login and POST /auth/register. */
export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  user: User;
}

export interface RefreshPayload {
  refresh_token: string;
}

export interface RefreshResponse {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
}

/** Normalized error shape produced by the API client's error interceptor. */
export interface ApiError {
  status: number;
  message: string;
  fieldErrors?: Record<string, string>;
}
