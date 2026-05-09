import { queryKeys } from "@/lib/queryKeys";
import { authService } from "@/services/auth.service";
import { useQuery } from "@tanstack/react-query";

export const useAllUsers = () => {
  return useQuery({
    queryKey: queryKeys.users.list(),
    queryFn: () => authService.listUsers(),
    staleTime: 2 * 60 * 1000,
  });
};
