import { useAuthStore } from "@/store/authStore";

/**
 * Convenience hook for reading auth state in components.
 * - isAuthenticated: true when an access token is present
 * - isInitialized: true once the silent refresh attempt has completed
 * - accessToken: the raw token (use sparingly; prefer apiClient for requests)
 */
export const useAuth = () => {
  const accessToken = useAuthStore((s) => s.accessToken);
  const isInitialized = useAuthStore((s) => s.isInitialized);

  return {
    isAuthenticated: !!accessToken,
    isInitialized,
    accessToken,
  };
};
