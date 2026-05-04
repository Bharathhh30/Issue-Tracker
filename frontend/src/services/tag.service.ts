import type { Tag } from "@/types/issue";

// Tags are created by issue creators. Existing tags are loaded from the backend
// once GET /api/v1/projects/{projectId}/tags is implemented.
export const tagService = {
  async listByProject(_projectId: string): Promise<Tag[]> {
    return [];
  },
};
