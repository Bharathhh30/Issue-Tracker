import { useAuthStore } from "@/store/authStore";
import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_URL ?? "";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true, // sends the httpOnly refresh_token cookie automatically
  headers: {
    "Content-Type": "application/json",
  },
});

// ── Request interceptor: attach in-memory access token ──────────────────────
apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken;
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ── Response interceptor: silent token refresh on 401 ───────────────────────
// When the access token expires the backend returns 401. We call /auth/refresh
// (the browser sends the httpOnly refresh cookie automatically because
// withCredentials=true), get a fresh access token, save it to the store,
// then replay the original request exactly once.
//
// A simple queue serialises concurrent failed requests so we only make
// one refresh call even if several requests expire at the same time.

let isRefreshing = false;
let pendingQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

const flushQueue = (err: unknown, token: string | null) => {
  for (const item of pendingQueue) {
    if (err) {
      item.reject(err);
    } else {
      item.resolve(token as string);
    }
  }
  pendingQueue = [];
};

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;

    // Skip refresh for auth endpoints themselves to avoid infinite loops
    const isAuthEndpoint =
      original?.url?.includes("/auth/refresh") ||
      original?.url?.includes("/auth/login") ||
      original?.url?.includes("/auth/register");

    if (error.response?.status === 401 && !original._retry && !isAuthEndpoint) {
      if (isRefreshing) {
        // Queue request until the in-flight refresh resolves
        return new Promise<string>((resolve, reject) => {
          pendingQueue.push({ resolve, reject });
        }).then((newToken) => {
          // Ensure headers object exists before setting Authorization
          if (!original.headers) {
            original.headers = {};
          }
          original.headers.Authorization = `Bearer ${newToken}`;
          return apiClient(original);
        });
      }

      original._retry = true;
      isRefreshing = true;

      try {
        const { data } = await apiClient.post<{ access_token: string }>("/api/v1/auth/refresh");
        const newToken = data.access_token;
        // Ensure headers object exists before setting Authorization
        if (!original.headers) {
          original.headers = {};
        }
        original.headers.Authorization = `Bearer ${newToken}`;

        flushQueue(null, newToken);
        return apiClient(original);
      } catch (refreshError) {
        flushQueue(refreshError, null);
        useAuthStore.getState().clearAuth();

        // Only redirect if not already on auth pages
        const isOnAuthPage =
          window.location.pathname.includes("/login") ||
          window.location.pathname.includes("/register") ||
          window.location.pathname.includes("/forgot-password") ||
          window.location.pathname.includes("/reset-password") ||
          window.location.pathname.includes("/mfa-challenge");

        if (!isOnAuthPage) {
          window.location.href = "/login";
        }
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

/**
 * Extracts a human-readable error message from an API error.
 * Handles two response shapes:
 *   - FastAPI validation: { detail: string | { msg: string }[] }
 *   - Auth-service domain errors: { error: { message: string } }
 */
export function getApiError(err: unknown, fallback: string): string {
  if (err && typeof err === "object" && "response" in err) {
    const response = (err as { response?: { data?: unknown } }).response;
    const data = response?.data;
    if (data && typeof data === "object") {
      // FastAPI format: { detail: string | [{msg: string}] }
      if ("detail" in data) {
        const detail = (data as { detail: unknown }).detail;
        if (typeof detail === "string") return detail;
        if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg;
      }
      // Auth-service format: { error: { message: string } }
      if ("error" in data) {
        const errorObj = (data as { error: unknown }).error;
        if (errorObj && typeof errorObj === "object" && "message" in errorObj) {
          const msg = (errorObj as { message: unknown }).message;
          if (typeof msg === "string") return msg;
        }
      }
    }
  }
  if (err instanceof Error) return err.message;
  return fallback;
}

/** Returns the HTTP status code from an Axios error, or null for network errors. */
export function getApiStatus(err: unknown): number | null {
  if (err && typeof err === "object" && "response" in err) {
    return (err as { response?: { status?: number } }).response?.status ?? null;
  }
  return null;
}
