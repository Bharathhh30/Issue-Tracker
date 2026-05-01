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

// Backend response wrappers
export interface DataResponse<T> {
  data: T;
  message: string;
}
