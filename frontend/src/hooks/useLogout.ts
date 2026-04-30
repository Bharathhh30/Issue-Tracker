import { authService } from "@/services/auth.service";
import { useAuthStore } from "@/store/authStore";

export const useLogout = () => {
  const clearAuth = useAuthStore((s) => s.clearAuth);

  const logout = async () => {
    clearAuth(); // immediately clear token in memory
    await authService.logout(); // call backend to invalidate refresh cookie
  };

  return { logout };
};
