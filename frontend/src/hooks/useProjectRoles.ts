import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useQuery } from "@tanstack/react-query";

export const useProjectRoles = (projectId: string) => {
  return useQuery({
    queryKey: queryKeys.roles.list(projectId),
    queryFn: () => projectService.getRoles(projectId),
    enabled: !!projectId,
    staleTime: 5 * 60 * 1000,
  });
};
