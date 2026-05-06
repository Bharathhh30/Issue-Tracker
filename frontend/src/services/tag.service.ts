import { apiClient } from "@/lib/api-client";
import type { Tag } from "@/types/issue";

export const tagService = {
  async listByProject(projectId: string): Promise<Tag[]> {
    const { data } = await apiClient.get<{
      data: { id: string; name: string; color_hex: string }[];
    }>(`/api/v1/projects/${projectId}/tags`);
    return data.data.map((t) => ({
      id: t.id,
      name: t.name,
      color: t.color_hex,
    }));
  },
};
