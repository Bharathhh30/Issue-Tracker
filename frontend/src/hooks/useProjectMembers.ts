import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useQuery } from "@tanstack/react-query";

export const useProjectMembers = (projectId: string) => {
  return useQuery({
    queryKey: queryKeys.members.list(projectId),
    queryFn: () => projectService.getMembers(projectId),
    enabled: !!projectId,
    staleTime: 2 * 60 * 1000,
  });
};
