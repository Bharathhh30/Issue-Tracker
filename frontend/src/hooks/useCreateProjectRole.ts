import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useMutation, useQueryClient } from "@tanstack/react-query";

export function useCreateProjectRole(projectId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: { code: string; label: string }) =>
      projectService.createRole(projectId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.roles(projectId) });
    },
  });
}
