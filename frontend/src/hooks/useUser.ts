import { apiClient } from "@/lib/api-client";
import { queryKeys } from "@/lib/queryKeys";
import type { UserListItem } from "@/types/project";
import { useQuery } from "@tanstack/react-query";

export const useUser = (userId: string) => {
  return useQuery({
    queryKey: queryKeys.users.detail(userId),
    queryFn: async () => {
      const { data } = await apiClient.get<{ data: UserListItem }>(`/api/v1/users/${userId}`);
      return data.data;
    },
    enabled: !!userId,
    staleTime: 5 * 60 * 1000,
    retry: 1,
  });
};
