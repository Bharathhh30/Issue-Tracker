// useCreateComment.ts
// Mutation hook for posting a new comment.
// On success: invalidates the comment list cache for this issue.

import { getApiError } from "@/lib/api-client";
import { queryKeys } from "@/lib/queryKeys";
import { commentService } from "@/services/comment.service";
import type { CreateCommentPayload } from "@/types/comment";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

interface UseCreateCommentOptions {
  onSuccess?: () => void;
}

export const useCreateComment = (issueId: string, { onSuccess }: UseCreateCommentOptions = {}) => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: CreateCommentPayload) => commentService.create(issueId, payload),
    onSuccess: () => {
      // Bust the comment list cache so the new comment appears immediately
      queryClient.invalidateQueries({
        queryKey: queryKeys.comments.list(issueId),
      });
      onSuccess?.();
    },
    onError: (err) => {
      toast.error(getApiError(err, "Failed to post comment"));
    },
  });
};
