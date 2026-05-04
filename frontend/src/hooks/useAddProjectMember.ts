import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useMutation, useQueryClient } from "@tanstack/react-query";

export function useAddProjectMember(projectId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ userId, roleId }: { userId: string; roleId: string }) =>
      projectService.addMember(projectId, userId, roleId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.members(projectId) });
    },
  });
}
