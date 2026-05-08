import type { PaginatedResponse } from "@/types/api";

export interface Tag {
  id: string;
  name: string;
  color: string;
}

export interface NewTag {
  name: string;
  color: string;
}

export interface IssueStatusLookup {
  id: string;
  code: string;
  label: string;
  is_terminal: boolean;
  sort_order: number;
}

export interface IssuePriorityLookup {
  id: string;
  code: string;
  label: string;
  color_hex: string;
  sort_order: number;
}

export interface IssueListItem {
  id: string;
  project_id: string;
  issue_key: string | null;
  title: string;
  status: IssueStatusLookup;
  priority: IssuePriorityLookup;
  assignee_id: string | null;
  assignee_username: string | null;
  reporter_id: string;
  reporter_username: string | null;
  due_date: string | null;
  story_points: number | null;
  tags: Tag[];
  created_at: string;
  updated_at: string;
}

export interface Issue extends IssueListItem {
  description: string | null;
}

export interface CreateIssuePayload {
  project_id: string;
  title: string;
  description?: string | null;
  status_id: string;
  priority_id: string;
  assignee_id?: string | null; // single assignee
  due_date?: string | null;
  story_points?: number | null;
  existing_tag_ids?: string[]; // existing tag UUIDs
  new_tags?: NewTag[]; // new tags with name + color
}

export interface UpdateIssuePayload {
  title?: string;
  description?: string | null;
  status_id?: string;
  priority_id?: string;
  assignee_id?: string | null;
  due_date?: string | null;
  story_points?: number | null;
  existing_tag_ids?: string[];
  new_tags?: NewTag[];
}

export interface IssueFilters {
  status_id?: string;
  priority_id?: string;
  assignee_id?: string;
  search?: string;
  tag_ids?: string[]; // multiple tag filter
  limit?: number;
  offset?: number;
}

export interface CommentResponse {
  id: string;
  issue_id: string;
  author_id: string;
  author_username: string | null;
  content: string;
  created_at: string;
  updated_at: string;
}

export type { PaginatedResponse };
