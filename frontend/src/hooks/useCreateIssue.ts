import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import type { CreateIssuePayload, Issue } from "@/types/issue";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

interface UseCreateIssueOptions {
  onSuccess?: (issue: Issue) => void;
}

export const useCreateIssue = ({ onSuccess }: UseCreateIssueOptions = {}) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: CreateIssuePayload) => issueService.create(payload),
    onSuccess: (issue) => {
      queryClient.invalidateQueries({ queryKey: ["issues", "list", issue.project_id] });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.detail(issue.project_id) });
      onSuccess?.(issue);
      toast.success("Issue created");
    },
    onError: () => {
      toast.error("Failed to create issue");
    },
  });
};
