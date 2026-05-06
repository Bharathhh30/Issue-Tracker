import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { CreateProjectPayload, Project } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";

interface UseCreateProjectOptions {
  onSuccess?: (project: Project) => void;
}

export const useCreateProject = (options?: UseCreateProjectOptions) => {
  const queryClient = useQueryClient();

  return useMutation<Project, Error, CreateProjectPayload>({
    mutationFn: projectService.create,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.myProjects() });
      options?.onSuccess?.(data);
    },
  });
};
