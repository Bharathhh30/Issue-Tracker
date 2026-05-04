import type { DataResponse } from "@/types/api";

export interface Project {
  id: string;
  name: string;
  description?: string;
  key_prefix: string;
  issue_seq: number;
  owner_id: string;
  is_deleted: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProjectListItem {
  id: string;
  name: string;
  description?: string;
  key_prefix: string;
  owner_id: string;
  is_deleted: boolean;
  created_at: string;
}

export interface CreateProjectPayload {
  name: string;
  description?: string;
  key_prefix: string;
}

export interface UpdateProjectPayload {
  name?: string;
  description?: string;
}

export interface ProjectRole {
  id: string;
  code: string;
  label: string;
  project_id: string | null;
}

export interface ProjectMember {
  id: string;
  user_id: string;
  role: ProjectRole;
  joined_at: string;
}

// Backend response wrappers
export interface DataResponse<T> {
  data: T;
  message: string;
}

export interface UserProjectsResponse {
  user_id: string;
  username: string | null;
  pm_projects: ProjectSummary[];
  member_projects: ProjectSummary[];
}

export interface ProjectRole {
  id: string;
  name: string;
}

export interface ProjectMember {
  id: string;
  username: string;
  display_name: string | null;
  avatar_url?: string | null;
}

export interface AddMemberPayload {
  user_id: string;
  role_id: string;
}

export type { DataResponse };
