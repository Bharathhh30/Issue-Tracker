import { apiClient } from "@/lib/api-client";
import type {
  AddMemberPayload,
  CreateProjectPayload,
  CreateRolePayload,
  DataResponse,
  Project,
  ProjectListItem,
  ProjectMember,
  ProjectRole,
  UpdateMemberRolePayload,
  UpdateProjectPayload,
  UpdateRolePayload,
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

  getRoles: async (projectId: string): Promise<ProjectRole[]> => {
    const { data } = await apiClient.get<DataResponse<ProjectRole[]>>(
      `/api/v1/projects/${projectId}/roles`
    );
    return data.data;
  },

  getMembers: async (projectId: string): Promise<ProjectMember[]> => {
    const { data } = await apiClient.get<DataResponse<ProjectMember[]>>(
      `/api/v1/projects/${projectId}/members`
    );
    return data.data;
  },

  createRole: async (projectId: string, payload: CreateRolePayload): Promise<ProjectRole> => {
    const { data } = await apiClient.post<DataResponse<ProjectRole>>(
      `/api/v1/projects/${projectId}/roles`,
      payload
    );
    return data.data;
  },

  addMember: async (projectId: string, payload: AddMemberPayload): Promise<ProjectMember> => {
    const { data } = await apiClient.post<DataResponse<ProjectMember>>(
      `/api/v1/projects/${projectId}/members`,
      payload
    );
    return data.data;
  },

  updateRole: async (
    projectId: string,
    roleId: string,
    payload: UpdateRolePayload
  ): Promise<ProjectRole> => {
    const { data } = await apiClient.patch<DataResponse<ProjectRole>>(
      `/api/v1/projects/${projectId}/roles/${roleId}`,
      payload
    );
    return data.data;
  },

  updateMemberRole: async (
    projectId: string,
    memberId: string,
    payload: UpdateMemberRolePayload
  ): Promise<ProjectMember> => {
    const { data } = await apiClient.patch<DataResponse<ProjectMember>>(
      `/api/v1/projects/${projectId}/members/${memberId}`,
      payload
    );
    return data.data;
  },
};
