import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import { useMutation, useQueryClient } from "@tanstack/react-query";

export const useAddMember = (projectId: string) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { user_id: string; role_id: string }) =>
      projectService.addMember(projectId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.members.list(projectId) });
    },
  });
};
