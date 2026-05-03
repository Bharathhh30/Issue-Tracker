import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";

export const useIssues = (projectId: string | undefined) => {
  return useQuery({
    queryKey: queryKeys.issues.list(projectId ?? ""),
    queryFn: () => issueService.listByProject(projectId!),
    enabled: !!projectId,
    staleTime: 30 * 1000,
  });
};