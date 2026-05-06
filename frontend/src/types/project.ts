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

export interface ProjectSummary {
  id: string;
  name: string;
  description: string | null;
  created_at: string;
  owner_id: string;
  owner_name: string | null;
}

export interface UserProjectsResponse {
  user_id: string;
  username: string | null;
  pm_projects: ProjectSummary[];
  member_projects: ProjectSummary[];
}

export interface ProjectRole {
  id: string;
  code: string;
  label: string;
  project_id: string | null;
  can_write_issues: boolean;
  can_delete_issues: boolean;
}

export interface ProjectMember {
  id: string; // membership record id
  user_id: string;
  role: ProjectRole;
  joined_at: string;
}

export interface UserListItem {
  id: string;
  username: string;
  display_name: string | null;
}

export interface CreateRolePayload {
  code: string;
  label: string;
  can_write_issues: boolean;
  can_delete_issues: boolean;
}

export interface AddMemberPayload {
  user_id: string;
  role_id: string;
}

export interface UpdateRolePayload {
  label?: string;
  can_write_issues?: boolean;
  can_delete_issues?: boolean;
}

export interface UpdateMemberRolePayload {
  role_id: string;
}

export type { DataResponse };
