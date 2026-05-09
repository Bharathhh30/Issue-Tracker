import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { UpdateMemberRolePayload } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

export const useUpdateMemberRole = (projectId: string) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ memberId, payload }: { memberId: string; payload: UpdateMemberRolePayload }) =>
      projectService.updateMemberRole(projectId, memberId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.members.list(projectId) });
      toast.success("Member role updated");
    },
    onError: () => toast.error("Failed to update member role"),
  });
};
