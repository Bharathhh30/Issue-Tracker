import { apiClient } from "@/lib/api-client";
import type {
  AuthResponse,
  ForgotPasswordPayload,
  LoginPayload,
  RegisterPayload,
  ResetPasswordPayload,
  User,
} from "@/types/auth";

export const authService = {
  login: async (payload: LoginPayload): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/api/v1/auth/login", payload);
    return data;
  },

  register: async (payload: RegisterPayload): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/api/v1/auth/register", payload);
    return data;
  },

  getMe: async (): Promise<User> => {
    const { data } = await apiClient.get<User>("/api/v1/users/me");
    return data;
  },

  forgotPassword: async (payload: ForgotPasswordPayload): Promise<void> => {
    await apiClient.post("/api/v1/auth/password-reset", payload);
  },

  resetPassword: async (payload: ResetPasswordPayload): Promise<void> => {
    await apiClient.post("/api/v1/auth/password-reset/confirm", payload);
  },

  logout: async () => {
    try {
      await apiClient.post("/api/v1/auth/logout");
    } finally {
      // Store and redirect are handled by the caller (useLogout / AuthGuard)
      window.location.href = "/login";
    }
  },
};
