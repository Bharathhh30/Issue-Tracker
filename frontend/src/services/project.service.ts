import { apiClient } from "@/lib/api-client";
import type { CreateProjectPayload, Project, ProjectListItem } from "@/types/project";

export const projectService = {
  list: async (): Promise<ProjectListItem[]> => {
    const { data } = await apiClient.get<ProjectListItem[]>("/api/v1/projects");
    return data;
  },

  create: async (payload: CreateProjectPayload): Promise<Project> => {
    const { data } = await apiClient.post<Project>("/api/v1/projects", payload);
    return data;
  },
};
