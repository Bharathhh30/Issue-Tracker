import { apiClient } from "@/lib/api-client";
import type {
  AddMemberPayload,
  CreateProjectPayload,
  Project,
  ProjectListItem,
  ProjectMemberResponse,
  UpdateProjectPayload,
} from "@/types/project";

export const projectService = {
  list: async (): Promise<ProjectListItem[]> => {
    const { data } = await apiClient.get<ProjectListItem[]>("/api/v1/projects");
    return data;
  },

  create: async (payload: CreateProjectPayload): Promise<Project> => {
    const { data } = await apiClient.post<Project>("/api/v1/projects", payload);
    return data;
  },

  update: async (projectId: string, payload: UpdateProjectPayload): Promise<Project> => {
    const { data } = await apiClient.patch<Project>(`/api/v1/projects/${projectId}`, payload);
    return data;
  },

  addMember: async (
    projectId: string,
    payload: AddMemberPayload
  ): Promise<ProjectMemberResponse> => {
    const { data } = await apiClient.post<ProjectMemberResponse>(
      `/api/v1/projects/${projectId}/members`,
      payload
    );
    return data;
  },
};
