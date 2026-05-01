import { apiClient } from "@/lib/api-client";
import type {
  CreateProjectPayload,
  DataResponse,
  Project,
  ProjectListItem,
  UpdateProjectPayload,
} from "@/types/project";

export const projectService = {
  list: async (): Promise<ProjectListItem[]> => {
    const { data } = await apiClient.get<DataResponse<ProjectListItem[]>>("/api/v1/projects");
    return data.data;
  },

  create: async (payload: CreateProjectPayload): Promise<Project> => {
    const { data } = await apiClient.post<DataResponse<Project>>("/api/v1/projects", payload);
    return data.data;
  },

  getById: async (projectId: string): Promise<Project> => {
    const { data } = await apiClient.get<DataResponse<Project>>(`/api/v1/projects/${projectId}`);
    return data.data;
  },

  update: async (projectId: string, payload: UpdateProjectPayload): Promise<Project> => {
    const { data } = await apiClient.patch<DataResponse<Project>>(
      `/api/v1/projects/${projectId}`,
      payload
    );
    return data.data;
  },

  remove: async (projectId: string): Promise<void> => {
    await apiClient.delete(`/api/v1/projects/${projectId}`);
  },
};
