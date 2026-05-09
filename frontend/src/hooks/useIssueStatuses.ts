import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import { useQuery } from "@tanstack/react-query";

export const useIssueStatuses = () =>
  useQuery({
    queryKey: queryKeys.issues.statuses(),
    queryFn: () => issueService.listStatuses(),
    staleTime: 10 * 60 * 1000,
  });
