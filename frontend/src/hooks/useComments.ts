// useComments.ts
// Fetches the paginated list of comments for a given issue.
// Polling every 30s keeps the list fresh without a full page reload.

import { queryKeys } from "@/lib/queryKeys";
import { commentService } from "@/services/comment.service";
import type { Comment } from "@/types/comment";
import { useQuery } from "@tanstack/react-query";

interface UseCommentsOptions {
  limit?: number;
  offset?: number;
}

export const useComments = (
  issueId: string,
  { limit = 20, offset = 0 }: UseCommentsOptions = {}
) => {
  return useQuery({
    queryKey: [...queryKeys.comments.list(issueId), { limit, offset }],
    queryFn: () => commentService.list(issueId, { limit, offset }),
    enabled: !!issueId,
    // Poll every 30 seconds so new comments from teammates appear automatically
    refetchInterval: 30_000,
    select: (res) => ({
      comments: res.data as Comment[],
      total: res.total,
      has_next: res.has_next,
    }),
  });
};
