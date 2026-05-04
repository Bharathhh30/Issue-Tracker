import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useQuery } from "@tanstack/react-query";

export function useProjectRoles(projectId: string) {
  return useQuery({
    queryKey: queryKeys.projects.roles(projectId),
    queryFn: () => projectService.getRoles(projectId),
    enabled: !!projectId,
    staleTime: 10 * 60 * 1000,
  });
}
