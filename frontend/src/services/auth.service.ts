// ──────────────────────────────────────────────
// Auth Service — API functions for authentication
// Stubs for now — replace with real API calls when backend is ready
// ──────────────────────────────────────────────

import type {
  AuthResponse,
  ForgotPasswordPayload,
  LoginPayload,
  RegisterPayload,
  ResetPasswordPayload,
  User,
} from "@/types/auth";

export const authService = {
  /**
   * POST /auth/login
   * Returns a JWT token + user object on success.
   */
  login: async (payload: LoginPayload): Promise<AuthResponse> => {
    // TODO: Replace with real API call — e.g. apiClient.post("/auth/login", payload)
    console.log("authService.login called with:", payload.email);
    return {
      access_token: "mock-jwt-token-xyz",
      token_type: "bearer",
      user: {
        id: "1",
        email: payload.email,
        name: "Test User",
        created_at: new Date().toISOString(),
      },
    };
  },

  /**
   * POST /auth/register
   * Creates a new user account. Returns JWT token + user on success.
   */
  register: async (payload: RegisterPayload): Promise<AuthResponse> => {
    // TODO: Replace with real API call
    console.log("authService.register called with:", payload.email);
    return {
      access_token: "mock-jwt-token-xyz",
      token_type: "bearer",
      user: {
        id: "2",
        email: payload.email,
        name: payload.name,
        created_at: new Date().toISOString(),
      },
    };
  },

  /**
   * POST /auth/forgot-password
   * Sends a password reset email. Returns a confirmation message.
   */
  forgotPassword: async (payload: ForgotPasswordPayload): Promise<{ message: string }> => {
    // TODO: Replace with real API call
    console.log("authService.forgotPassword called with:", payload.email);
    return {
      message: "If an account exists with this email, a reset link has been sent.",
    };
  },

  /**
   * POST /auth/reset-password
   * Resets the password using the token from the email link.
   */
  resetPassword: async (payload: ResetPasswordPayload): Promise<{ message: string }> => {
    // TODO: Replace with real API call
    console.log("authService.resetPassword called with token:", payload.token);
    return {
      message: "Your password has been reset successfully.",
    };
  },

  /**
   * GET /auth/me
   * Returns the currently authenticated user.
   */
  getMe: async (): Promise<User> => {
    // TODO: Replace with real API call
    const token = localStorage.getItem("access_token");
    if (!token) {
      throw new Error("No token found");
    }
    return {
      id: "1",
      email: "test@example.com",
      name: "Test User",
      created_at: new Date().toISOString(),
    };
  },
};
