import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import { useQuery } from "@tanstack/react-query";

export const useIssuePriorities = () =>
  useQuery({
    queryKey: queryKeys.issues.priorities(),
    queryFn: () => issueService.listPriorities(),
    staleTime: 10 * 60 * 1000,
  });
