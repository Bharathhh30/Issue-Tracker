// useUpdateComment.ts
// Mutation hook for editing an existing comment.
// Backend enforces 403 if the caller is not the comment author.
// On success: invalidates the comment list so the edited text appears.

import { getApiError } from "@/lib/api-client";
import { queryKeys } from "@/lib/queryKeys";
import { commentService } from "@/services/comment.service";
import type { UpdateCommentPayload } from "@/types/comment";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

interface UseUpdateCommentOptions {
  onSuccess?: () => void;
}

export const useUpdateComment = (
  issueId: string,
  commentId: string,
  { onSuccess }: UseUpdateCommentOptions = {}
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: UpdateCommentPayload) =>
      commentService.update(issueId, commentId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: queryKeys.comments.list(issueId),
      });
      onSuccess?.();
      toast.success("Comment updated");
    },
    onError: (err) => {
      toast.error(getApiError(err, "Failed to update comment"));
    },
  });
};
