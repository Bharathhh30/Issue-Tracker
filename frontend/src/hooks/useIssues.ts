import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import { useQuery } from "@tanstack/react-query";

export const useIssues = (projectId: string | undefined) => {
  return useQuery({
    queryKey: queryKeys.issues.list(projectId ?? ""),
    queryFn: () => issueService.listByProject(projectId ?? ""),
    enabled: !!projectId,
    staleTime: 30 * 1000,
  });
};
