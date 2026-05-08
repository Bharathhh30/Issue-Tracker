import { apiClient } from "@/lib/api-client";
import type { DataResponse } from "@/types/api";
import type {
  CommentResponse,
  CreateIssuePayload,
  Issue,
  IssueFilters,
  IssueListItem,
  IssuePriorityLookup,
  IssueStatusLookup,
  PaginatedResponse,
  UpdateIssuePayload,
} from "@/types/issue";

export const issueService = {
  async listStatuses(): Promise<IssueStatusLookup[]> {
    const { data } =
      await apiClient.get<DataResponse<IssueStatusLookup[]>>("/api/v1/issues/statuses");
    return data.data;
  },

  async listPriorities(): Promise<IssuePriorityLookup[]> {
    const { data } = await apiClient.get<DataResponse<IssuePriorityLookup[]>>(
      "/api/v1/issues/priorities"
    );
    return data.data;
  },

  async listByProject(
    projectId: string,
    filters?: IssueFilters
  ): Promise<PaginatedResponse<IssueListItem>> {
    const params = {
      project_id: projectId,
      ...filters,
    };
    const { data } = await apiClient.get<PaginatedResponse<IssueListItem>>("/api/v1/issues", {
      params,
    });
    return data;
  },

  async create(payload: CreateIssuePayload): Promise<Issue> {
    const { data } = await apiClient.post<DataResponse<Issue>>("/api/v1/issues", payload);
    return data.data;
  },

  async getById(issueId: string): Promise<Issue> {
    const { data } = await apiClient.get<DataResponse<Issue>>(`/api/v1/issues/${issueId}`);
    return data.data;
  },

  async update(issueId: string, payload: UpdateIssuePayload): Promise<Issue> {
    const { data } = await apiClient.patch<DataResponse<Issue>>(
      `/api/v1/issues/${issueId}`,
      payload
    );
    return data.data;
  },

  async remove(issueId: string): Promise<void> {
    await apiClient.delete(`/api/v1/issues/${issueId}`);
  },

  async listComments(
    issueId: string,
    params?: { limit?: number; offset?: number }
  ): Promise<PaginatedResponse<CommentResponse>> {
    const { data } = await apiClient.get<PaginatedResponse<CommentResponse>>(
      `/api/v1/issues/${issueId}/comments`,
      { params }
    );
    return data;
  },
};
