import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";

export const useIssueStatuses = () =>
  useQuery({
    queryKey: queryKeys.issues.statuses(),
    queryFn: () => issueService.listStatuses(),
    staleTime: 10 * 60 * 1000,
  });