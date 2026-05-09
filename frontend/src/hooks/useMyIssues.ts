import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import type { IssueListItem } from "@/types/issue";
import type { ProjectSummary } from "@/types/project";
import { useQueries } from "@tanstack/react-query";
import { useCurrentUser } from "./useCurrentUser";
import { useMyProjects } from "./useMyProjects";

interface IssueWithProject extends IssueListItem {
  project: ProjectSummary;
}

export const useMyIssues = () => {
  const { data: currentUser } = useCurrentUser();
  const { data: userProjects } = useMyProjects();

  const allProjects = [
    ...(userProjects?.pm_projects ?? []),
    ...(userProjects?.member_projects ?? []),
  ];

  const queries = useQueries({
    queries: allProjects.map((project) => ({
      queryKey: queryKeys.issues.list(project.id, { assignee_id: currentUser?.id }),
      queryFn: () => issueService.listByProject(project.id, { assignee_id: currentUser?.id }),
      enabled: !!currentUser?.id,
      staleTime: 30 * 1000,
    })),
  });

  const isLoading = queries.some((q) => q.isLoading) || !userProjects || !currentUser;
  const isError = queries.some((q) => q.isError);

  const issues: IssueWithProject[] = queries.flatMap((q, i) => {
    if (!q.data) return [];
    const items = q.data.data ?? [];
    return items.map((issue: IssueListItem) => ({
      ...issue,
      project: allProjects[i],
    }));
  });

  return {
    data: issues,
    isLoading,
    isError,
    error: queries.find((q) => q.error)?.error,
  };
};
