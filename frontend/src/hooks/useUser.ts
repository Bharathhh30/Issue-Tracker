import { queryKeys } from "@/lib/queryKeys";
import { getUser } from "@/services/auth.service";
import { useQuery } from "@tanstack/react-query";

export const useUser = (userId: string) => {
  return useQuery({
    queryKey: queryKeys.users.detail(userId),
    queryFn: () => getUser(userId),
    enabled: !!userId,
    staleTime: 5 * 60 * 1000,
    retry: 1,
  });
};
