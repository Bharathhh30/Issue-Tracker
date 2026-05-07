// useDeleteComment.ts
// Mutation hook for soft-deleting a comment.
// Backend enforces 403 if the caller is not the comment author.
// Returns 204 no body on success.

import { getApiError } from "@/lib/api-client";
import { queryKeys } from "@/lib/queryKeys";
import { commentService } from "@/services/comment.service";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

interface UseDeleteCommentOptions {
  onSuccess?: () => void;
}

export const useDeleteComment = (
  issueId: string,
  commentId: string,
  { onSuccess }: UseDeleteCommentOptions = {}
) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => commentService.remove(issueId, commentId),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: queryKeys.comments.list(issueId),
      });
      onSuccess?.();
      toast.success("Comment deleted");
    },
    onError: (err) => {
      toast.error(getApiError(err, "Failed to delete comment"));
    },
  });
};
