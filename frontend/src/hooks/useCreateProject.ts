import { queryKeys } from "@/lib/queryKeys";
import { projectService } from "@/services/project.service";
import type { CreateProjectPayload, Project, ProjectListItem } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";

export const useCreateProject = () => {
  const queryClient = useQueryClient();

  return useMutation<Project, Error, CreateProjectPayload>({
    mutationFn: projectService.create,
    onMutate: async (newProject) => {
      await queryClient.cancelQueries({ queryKey: queryKeys.projects.all });
      const previous = queryClient.getQueryData<ProjectListItem[]>(queryKeys.projects.list());

      queryClient.setQueryData<ProjectListItem[]>(queryKeys.projects.list(), (old) => [
        ...(old ?? []),
        {
          id: crypto.randomUUID(),
          name: newProject.name,
          description: newProject.description ?? null,
          key_prefix: newProject.key_prefix,
          owner_id: "",
          is_archived: false,
          created_at: new Date().toISOString(),
        },
      ]);

      return { previous };
    },
    onError: (_err, _variables, context) => {
      if (context?.previous) {
        queryClient.setQueryData(queryKeys.projects.list(), context.previous);
      }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.projects.all });
    },
  });
};
