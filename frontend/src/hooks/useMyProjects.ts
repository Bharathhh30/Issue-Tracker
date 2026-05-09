import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useQuery } from "@tanstack/react-query";

export const useMyProjects = () => {
  return useQuery({
    queryKey: queryKeys.projects.myProjects(),
    queryFn: () => projectService.getMyProjects(),
    staleTime: 30 * 1000,
  });
};
