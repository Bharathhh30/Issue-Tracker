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
    list: (projectId: string) => ["issues", "list", projectId] as const,
    detail: (id: string) => ["issues", "detail", id] as const,
  },
  auth: {
    me: () => ["auth", "me"] as const,
  },
  users: {
    me: ["users", "me"] as const,
    list: () => ["users", "list"] as const,
    detail: (id: string) => ["users", id] as const,
  },
};
