import { apiClient } from "@/lib/api-client";
import type {
  AuthResponse,
  ForgotPasswordPayload,
  LoginPayload,
  RegisterPayload,
  ResetPasswordPayload,
  User,
  UserProfile,
} from "@/types/auth";
import type { UserListItem } from "@/types/project";

export const authService = {
  loginRaw: async (payload: LoginPayload) => {
    const response = await apiClient.post("/api/v1/auth/login", payload, {
      validateStatus: (status) => status === 200 || status === 202,
    });
    return response;
  },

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
    await apiClient.post("/api/v1/auth/logout");
  },

  listUsers: async (): Promise<UserListItem[]> => {
    const { data } = await apiClient.get<{ data: UserListItem[] }>("/api/v1/users");
    return data.data;
  },
};

export const getUser = async (userId: string): Promise<UserProfile> => {
  const { data } = await apiClient.get<UserProfile>(`/internal/users/${userId}`);
  return data;
};
