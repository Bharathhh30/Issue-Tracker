export interface Project {
  id: string;
  name: string;
  description: string | null;
  key_prefix: string;
  issue_seq: number;
  owner_id: string;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProjectListItem {
  id: string;
  name: string;
  description: string | null;
  key_prefix: string;
  owner_id: string;
  is_archived: boolean;
  created_at: string;
}

export interface CreateProjectPayload {
  name: string;
  description?: string | null;
  key_prefix: string;
}

export interface UpdateProjectPayload {
  name?: string;
  description?: string | null;
}

export interface AddMemberPayload {
  user_id: string;
  role_code: string;
}

export interface ProjectMemberResponse {
  id: string;
  user_id: string;
  role: {
    id: string;
    code: string;
    label: string;
    project_id: string;
  };
  joined_at: string;
}
