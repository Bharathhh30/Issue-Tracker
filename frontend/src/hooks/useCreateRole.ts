import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { CreateRolePayload } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";

export const useCreateRole = (projectId: string) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateRolePayload) => projectService.createRole(projectId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.roles.list(projectId) });
    },
  });
};
