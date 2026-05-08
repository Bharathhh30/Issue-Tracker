import { issueService } from "@/services/issue.service";
import type { CommentResponse } from "@/types/issue";
import { useQueries } from "@tanstack/react-query";
import { useMemo } from "react";
import { useCurrentUser } from "./useCurrentUser";
import { useMyIssues } from "./useMyIssues";

export const useMyComments = () => {
  const { data: currentUser } = useCurrentUser();
  const { data: issues, isLoading: issuesLoading } = useMyIssues();

  const commentQueries = useQueries({
    queries: (issues ?? []).map((issue) => ({
      queryKey: ["comments", "list", issue.id],
      queryFn: () => issueService.listComments(issue.id, { limit: 100 }),
      enabled: !!currentUser?.id && (issues?.length ?? 0) > 0,
      staleTime: 30 * 1000,
    })),
  });

  const isLoading = issuesLoading || commentQueries.some((q) => q.isLoading);

  const data = useMemo<CommentResponse[]>(() => {
    if (!currentUser?.id) return [];
    return commentQueries
      .flatMap((q) => q.data?.data ?? [])
      .filter((c) => c.author_id === currentUser.id)
      .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  }, [commentQueries, currentUser?.id]);

  return { data, isLoading, totalCount: data.length };
};
