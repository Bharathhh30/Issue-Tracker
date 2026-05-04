export const queryKeys = {
  projects: {
    all: ["projects"] as const,
    list: () => ["projects", "list"] as const,
    detail: (id: string) => ["projects", "detail", id] as const,
    members: (id: string) => ["projects", "members", id] as const,
    roles: (id: string) => ["projects", "roles", id] as const,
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
    list: () => ["users", "list"] as const,
    detail: (id: string) => ["users", id] as const,
  },
  tags: {
    list: (projectId: string) => ["tags", "list", projectId] as const,
  },
  members: {
    list: (projectId: string) => ["members", "list", projectId] as const,
  },
};
