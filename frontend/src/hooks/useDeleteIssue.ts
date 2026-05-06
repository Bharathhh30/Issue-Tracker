import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import { useMutation, useQueryClient } from "@tanstack/react-query";

interface UseDeleteIssueOptions {
  projectId: string;
  onSuccess?: () => void;
}

export const useDeleteIssue = (
  issueId: string,
  { projectId, onSuccess }: UseDeleteIssueOptions = { projectId: "" }
) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => issueService.remove(issueId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["issues", "list", projectId] });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.detail(projectId) });
      queryClient.removeQueries({ queryKey: queryKeys.issues.detail(issueId) });
      onSuccess?.();
    },
  });
};
