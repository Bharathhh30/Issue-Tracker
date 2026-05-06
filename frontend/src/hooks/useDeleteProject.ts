import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useMutation, useQueryClient } from "@tanstack/react-query";

interface UseDeleteProjectOptions {
  onSuccess?: () => void;
}

export const useDeleteProject = (options?: UseDeleteProjectOptions) => {
  const queryClient = useQueryClient();

  return useMutation<void, Error, string>({
    mutationFn: (projectId) => projectService.remove(projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.myProjects() });
      options?.onSuccess?.();
    },
  });
};
