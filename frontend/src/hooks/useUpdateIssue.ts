import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import type { Issue, UpdateIssuePayload } from "@/types/issue";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

interface UseUpdateIssueOptions {
  onSuccess?: (issue: Issue) => void;
}

export const useUpdateIssue = (issueId: string, { onSuccess }: UseUpdateIssueOptions = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: UpdateIssuePayload) => issueService.update(issueId, payload),
    onSuccess: (issue) => {
      queryClient.invalidateQueries({ queryKey: ["issues", "list", issue.project_id] });
      queryClient.invalidateQueries({ queryKey: queryKeys.issues.detail(issue.id) });
      onSuccess?.(issue);
      toast.success("Issue updated");
    },
  });
};
