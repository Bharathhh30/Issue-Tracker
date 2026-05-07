export const queryKeys = {
  projects: {
    all: ["projects"] as const,
    list: () => ["projects", "list"] as const,
    myProjects: () => ["projects", "me"] as const,
    detail: (id: string) => ["projects", "detail", id] as const,
  },
  issues: {
    all: ["issues"] as const,
    statuses: () => ["issues", "statuses"] as const,
    priorities: () => ["issues", "priorities"] as const,
    list: (projectId: string, filters?: Record<string, unknown>) =>
      ["issues", "list", projectId, filters] as const,
    detail: (id: string) => ["issues", "detail", id] as const,
  },
  auth: {
    me: () => ["auth", "me"] as const,
  },
  users: {
    list: () => ["users", "list"] as const,
    me: ["users", "me"] as const,
    detail: (id: string) => ["users", id] as const,
  },
  tags: {
    list: (projectId: string) => ["tags", "list", projectId] as const,
  },
  members: {
    list: (projectId: string) => ["members", "list", projectId] as const,
  },
  roles: {
    list: (projectId: string) => ["roles", "list", projectId] as const,
  },
  comments: {
    // All comments for a specific issue (paginated)
    list: (issueId: string) => ["comments", "list", issueId] as const,
  },
};
