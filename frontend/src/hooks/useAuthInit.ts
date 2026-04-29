import { apiClient } from "@/lib/api-client";
import { useAuthStore } from "@/store/authStore";
import { useEffect } from "react";

/**
 * Called once on app mount. Attempts a silent token refresh using the
 * httpOnly refresh cookie. If it succeeds the user stays logged in across
 * page reloads. If it fails (no cookie / expired) the store stays empty
 * and the user is sent to /login by AuthGuard.
 */
export const useAuthInit = () => {
  const setAccessToken = useAuthStore((s) => s.setAccessToken);
  const setInitialized = useAuthStore((s) => s.setInitialized);

  // biome-ignore lint/correctness/useExhaustiveDependencies: run once on mount only
  useEffect(() => {
    apiClient
      .post<{ access_token: string }>("/api/v1/auth/refresh")
      .then(({ data }) => {
        setAccessToken(data.access_token);
      })
      .catch(() => {
        // No valid session — AuthGuard will redirect to /login
      })
      .finally(() => {
        setInitialized();
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
};
