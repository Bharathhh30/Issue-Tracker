import { authService } from "@/services/auth.service";
import { useAuthStore } from "@/store/authStore";

export const useLogout = () => {
  const clearAuth = useAuthStore((s) => s.clearAuth);

  const logout = async () => {
    clearAuth(); // immediately clear token in memory
    try {
      await authService.logout(); // call backend to invalidate refresh cookie
    } catch {
      // Silently handle logout API errors - local logout already completed
    }
  };

  return { logout };
};
