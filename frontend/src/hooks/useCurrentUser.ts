import { authService } from "@/services/auth.service";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "./useAuth";

export const useCurrentUser = () => {
  const { isAuthenticated } = useAuth();

  return useQuery({
    queryKey: ["current-user"],
    queryFn: () => authService.getMe(),
    enabled: isAuthenticated,
    staleTime: 5 * 60 * 1000, // 5 minutes
    retry: 1,
  });
};
