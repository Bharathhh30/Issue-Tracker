export interface IssueStatusLookup {
  id: string;
  code: string;
  label: string;
  is_terminal: boolean;
}

export interface IssuePriorityLookup {
  id: string;
  code: string;
  label: string;
  color_hex: string;
}

export interface IssueListItem {
  id: string;
  project_id: string;
  issue_key: string | null;
  title: string;
  status: IssueStatusLookup;
  priority: IssuePriorityLookup;
  assignee_id: string | null;
  reporter_id: string;
  due_date: string | null;
  story_points: number | null;
  tags: { id: string; name: string }[];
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
  assignee_id?: string | null;
  due_date?: string | null;
  story_points?: number | null;
  tag_ids?: string[] | null;
}

export interface UpdateIssuePayload {
  title?: string;
  description?: string | null;
  status_id?: string;
  priority_id?: string;
  assignee_id?: string | null;
  due_date?: string | null;
  story_points?: number | null;
}
