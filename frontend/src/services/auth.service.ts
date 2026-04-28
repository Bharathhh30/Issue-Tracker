import type { AuthResponse } from "../types/auth";

// We will use localStorage to simulate JWT storage for now
const TOKEN_KEY = "auth_token";

export const authService = {
  async login(email: string, password: string): Promise<AuthResponse> {
    // Simulate API delay
    await new Promise((resolve) => setTimeout(resolve, 1000));

    if (email === "test@example.com" && password === "password123") {
      const mockResponse: AuthResponse = {
        user: { id: "1", email, username: "testuser" },
        token: "mock-jwt-token",
      };
      localStorage.setItem(TOKEN_KEY, mockResponse.token);
      return mockResponse;
    }
    throw new Error("Invalid credentials");
  },

  async register(email: string, username: string, _password: string): Promise<AuthResponse> {
    await new Promise((resolve) => setTimeout(resolve, 1000));

    const mockResponse: AuthResponse = {
      user: { id: "2", email, username },
      token: "mock-jwt-token-new",
    };
    localStorage.setItem(TOKEN_KEY, mockResponse.token);
    return mockResponse;
  },

  async forgotPassword(email: string): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    console.log(`Reset link sent to ${email}`);
  },

  async resetPassword(token: string, _password: string): Promise<void> {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    console.log(`Password reset with token ${token}`);
  },

  logout(): void {
    localStorage.removeItem(TOKEN_KEY);
  },

  getToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  },
};
