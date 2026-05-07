// Comment types — mirrors app/schemas/comment.py CommentResponse

export interface Comment {
  id: string;
  issue_id: string;
  author_id: string;
  author_username: string | null; // enriched by comment_service via resolve_usernames
  content: string;
  created_at: string;
  updated_at: string;
}

// POST /api/v1/issues/{issue_id}/comments
export interface CreateCommentPayload {
  content: string; // min 1, max 10000 chars
}

// PATCH /api/v1/issues/{issue_id}/comments/{comment_id}
export interface UpdateCommentPayload {
  content: string; // min 1, max 10000 chars
}
