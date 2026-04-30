export interface Project {
  id: string;
  name: string;
  description?: string;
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
  description?: string;
}

export interface CreateProjectPayload {
  name: string;
  description?: string;
  key_prefix: string;
}
