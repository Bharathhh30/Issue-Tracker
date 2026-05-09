import { queryKeys } from "@/lib/queryKeys";
import { tagService } from "@/services/tag.service";
import { useQuery } from "@tanstack/react-query";

export const useProjectTags = (projectId: string) => {
  return useQuery({
    queryKey: queryKeys.tags.list(projectId),
    queryFn: () => tagService.listByProject(projectId),
    enabled: !!projectId,
    staleTime: 5 * 60 * 1000,
  });
};
