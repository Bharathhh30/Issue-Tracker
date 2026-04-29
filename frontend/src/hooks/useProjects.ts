import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { ProjectListItem } from "@/types/project";
import { useQuery } from "@tanstack/react-query";

export const useProjects = () => {
  return useQuery<ProjectListItem[]>({
    queryKey: queryKeys.projects.list(),
    queryFn: projectService.list,
    staleTime: 60_000,
    gcTime: 300_000,
    retry: 1,
  });
};
