import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import type { IssueFilters } from "@/types/issue";
import { useQuery } from "@tanstack/react-query";

export const useIssues = (projectId: string | undefined, filters?: IssueFilters) => {
  return useQuery({
    queryKey: queryKeys.issues.list(projectId ?? "", filters as Record<string, unknown>),
    queryFn: () => issueService.listByProject(projectId ?? "", filters),
    enabled: !!projectId,
    staleTime: 30 * 1000,
  });
};
