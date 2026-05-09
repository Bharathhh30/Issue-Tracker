// useComments.ts
// Fetches the paginated list of comments for a given issue.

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
    select: (res) => ({
      comments: res.data as Comment[],
      total: res.total,
      has_next: res.has_next,
    }),
  });
};
