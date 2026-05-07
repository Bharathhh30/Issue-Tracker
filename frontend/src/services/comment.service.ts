// comment.service.ts
// Mirrors the Comments Router from project-service:
//   POST   /api/v1/issues/{issueId}/comments         → create
//   GET    /api/v1/issues/{issueId}/comments          → list (paginated)
//   PATCH  /api/v1/issues/{issueId}/comments/{id}    → update
//   DELETE /api/v1/issues/{issueId}/comments/{id}    → remove (204)

import { apiClient } from "@/lib/api-client";
import type { DataResponse, PaginatedResponse } from "@/types/api";
import type { Comment, CreateCommentPayload, UpdateCommentPayload } from "@/types/comment";

export const commentService = {
  // POST /api/v1/issues/{issueId}/comments → 201 CommentResponse
  async create(issueId: string, payload: CreateCommentPayload): Promise<Comment> {
    const { data } = await apiClient.post<DataResponse<Comment>>(
      `/api/v1/issues/${issueId}/comments`,
      payload
    );
    return data.data;
  },

  // GET /api/v1/issues/{issueId}/comments?limit=20&offset=0
  // Returns PaginatedResponse — { data: Comment[], total, has_next }
  async list(
    issueId: string,
    params: { limit?: number; offset?: number } = {}
  ): Promise<PaginatedResponse<Comment>> {
    const { data } = await apiClient.get<PaginatedResponse<Comment>>(
      `/api/v1/issues/${issueId}/comments`,
      { params: { limit: params.limit ?? 20, offset: params.offset ?? 0 } }
    );
    return data;
  },

  // PATCH /api/v1/issues/{issueId}/comments/{commentId}
  // Only the comment author can edit — backend enforces 403 otherwise
  async update(
    issueId: string,
    commentId: string,
    payload: UpdateCommentPayload
  ): Promise<Comment> {
    const { data } = await apiClient.patch<DataResponse<Comment>>(
      `/api/v1/issues/${issueId}/comments/${commentId}`,
      payload
    );
    return data.data;
  },

  // DELETE /api/v1/issues/{issueId}/comments/{commentId} → 204 no body
  // Only the comment author can delete — backend enforces 403 otherwise
  async remove(issueId: string, commentId: string): Promise<void> {
    await apiClient.delete(`/api/v1/issues/${issueId}/comments/${commentId}`);
  },
};
