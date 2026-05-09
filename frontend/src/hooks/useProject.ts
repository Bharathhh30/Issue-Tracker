import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { Project } from "@/types/project";
import { useQuery } from "@tanstack/react-query";

export const useProject = (projectId: string) => {
  return useQuery<Project>({
    queryKey: queryKeys.projects.detail(projectId),
    queryFn: () => projectService.getById(projectId),
    enabled: !!projectId && projectId !== "",
    staleTime: 60_000,
    gcTime: 300_000,
    retry: 2,
  });
};
