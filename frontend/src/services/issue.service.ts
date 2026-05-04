import { apiClient } from "@/lib/api-client";
import type {
  CreateIssuePayload,
  Issue,
  IssueListItem,
  IssuePriorityLookup,
  IssueStatusLookup,
  UpdateIssuePayload,
} from "@/types/issue";

export const issueService = {
  async listStatuses(): Promise<IssueStatusLookup[]> {
    const { data } = await apiClient.get<{ data: IssueStatusLookup[] }>("/api/v1/issues/statuses");
    return data.data;
  },

  async listPriorities(): Promise<IssuePriorityLookup[]> {
    const { data } = await apiClient.get<{ data: IssuePriorityLookup[] }>(
      "/api/v1/issues/priorities"
    );
    return data.data;
  },

  async listByProject(projectId: string): Promise<IssueListItem[]> {
    const { data } = await apiClient.get<{ data: IssueListItem[] }>("/api/v1/issues", {
      params: { project_id: projectId },
    });
    return data.data;
  },

  async create(payload: CreateIssuePayload): Promise<Issue> {
    const { data } = await apiClient.post<{ data: Issue }>("/api/v1/issues", payload);
    return data.data;
  },

  async getById(issueId: string): Promise<Issue> {
    const { data } = await apiClient.get<{ data: Issue }>(`/api/v1/issues/${issueId}`);
    return data.data;
  },

  async update(issueId: string, payload: UpdateIssuePayload): Promise<Issue> {
    const { data } = await apiClient.patch<{ data: Issue }>(`/api/v1/issues/${issueId}`, payload);
    return data.data;
  },

  async remove(issueId: string): Promise<void> {
    await apiClient.delete(`/api/v1/issues/${issueId}`);
  },
};
