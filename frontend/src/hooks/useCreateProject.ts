import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { CreateProjectPayload, Project } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";

export const useCreateProject = () => {
  const queryClient = useQueryClient();

  return useMutation<Project, Error, CreateProjectPayload>({
    mutationFn: projectService.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.all });
    },
  });
};
