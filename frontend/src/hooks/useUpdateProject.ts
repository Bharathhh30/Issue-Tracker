import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { Project, UpdateProjectPayload } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";

interface UseUpdateProjectOptions {
  onSuccess?: (project: Project) => void;
}

export const useUpdateProject = (projectId: string, options?: UseUpdateProjectOptions) => {
  const queryClient = useQueryClient();

  return useMutation<Project, Error, UpdateProjectPayload>({
    mutationFn: (payload) => projectService.update(projectId, payload),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.myProjects() });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.detail(projectId) });
      options?.onSuccess?.(data);
    },
  });
};
