import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useQuery } from "@tanstack/react-query";

export function useProjectMembers(projectId: string) {
  return useQuery({
    queryKey: queryKeys.projects.members(projectId),
    queryFn: () => projectService.getMembers(projectId),
    enabled: !!projectId,
    staleTime: 2 * 60 * 1000,
  });
}
