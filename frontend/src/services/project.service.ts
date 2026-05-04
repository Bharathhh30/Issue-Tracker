import { apiClient } from "@/lib/api-client";
import type {
  AddMemberPayload,
  CreateProjectPayload,
  DataResponse,
  Project,
  ProjectListItem,
  ProjectMember,
  ProjectRole,
  UpdateProjectPayload,
  UserProjectsResponse,
} from "@/types/project";

export const projectService = {
  list: async (): Promise<ProjectListItem[]> => {
    const { data } = await apiClient.get<DataResponse<ProjectListItem[]>>("/api/v1/projects");
    return data.data;
  },

  getMyProjects: async (): Promise<UserProjectsResponse> => {
    const { data } = await apiClient.get<DataResponse<UserProjectsResponse>>("/api/v1/projects/me");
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

  getMembers: async (projectId: string): Promise<ProjectMember[]> => {
    const { data } = await apiClient.get<DataResponse<ProjectMember[]>>(
      `/api/v1/projects/${projectId}/members`
    );
    return data.data;
  },

  addMember: async (projectId: string, userId: string, roleId: string): Promise<ProjectMember> => {
    const { data } = await apiClient.post<DataResponse<ProjectMember>>(
      `/api/v1/projects/${projectId}/members`,
      { user_id: userId, role_id: roleId }
    );
    return data.data;
  },

  getRoles: async (projectId: string): Promise<ProjectRole[]> => {
    const { data } = await apiClient.get<DataResponse<ProjectRole[]>>(
      `/api/v1/projects/${projectId}/roles`
    );
    return data.data;
  },

  createRole: async (
    projectId: string,
    payload: { code: string; label: string }
  ): Promise<ProjectRole> => {
    const { data } = await apiClient.post<DataResponse<ProjectRole>>(
      `/api/v1/projects/${projectId}/roles`,
      payload
    );
    return data.data;
  },
};
