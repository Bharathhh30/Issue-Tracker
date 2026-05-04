import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import { useQuery } from "@tanstack/react-query";

export const useIssue = (issueId: string) => {
  return useQuery({
    queryKey: queryKeys.issues.detail(issueId),
    queryFn: () => issueService.getById(issueId),
    enabled: !!issueId,
    staleTime: 30 * 1000,
  });
};
