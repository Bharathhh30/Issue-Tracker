import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { UpdateRolePayload } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";

export const useUpdateRole = (projectId: string) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ roleId, payload }: { roleId: string; payload: UpdateRolePayload }) =>
      projectService.updateRole(projectId, roleId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.roles.list(projectId) });
      toast.success("Role updated");
    },
    onError: () => toast.error("Failed to update role"),
  });
};
