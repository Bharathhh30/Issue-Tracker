import { queryKeys } from "@/lib/queryKeys";
import { getUsers } from "@/services/auth.service";
import { useQuery } from "@tanstack/react-query";

export const useUsers = () =>
  useQuery({
    queryKey: queryKeys.users.list(),
    queryFn: getUsers,
    staleTime: 5 * 60 * 1000,
  });
