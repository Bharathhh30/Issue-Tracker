import { AssigneeKanban } from "@/components/kanban/AssigneeKanban";
import { CustomKanban } from "@/components/kanban/CustomKanban";
import PageWrapper from "@/components/motion/PageWrapper";
import CreateIssueDialog from "@/components/projects/CreateIssueDialog";
import EditProjectDialog from "@/components/projects/EditProjectDialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PageLoader } from "@/components/ui/page-loader";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAddMember } from "@/hooks/useAddMember";
import { useAllUsers } from "@/hooks/useAllUsers";
import { useCreateRole } from "@/hooks/useCreateRole";
import { useCurrentUser } from "@/hooks/useCurrentUser";
import { useDeleteProject } from "@/hooks/useDeleteProject";
import { useIssues } from "@/hooks/useIssues";
import { useProject } from "@/hooks/useProject";
import { useProjectMembers } from "@/hooks/useProjectMembers";
import { useProjectRoles } from "@/hooks/useProjectRoles";
import { useUpdateMemberRole } from "@/hooks/useUpdateMemberRole";
import { useUpdateRole } from "@/hooks/useUpdateRole";
import { issueService } from "@/services/issue.service";
import type { ProjectRole, UserListItem } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowLeft,
  ChevronDown,
  ChevronUp,
  CircleDot,
  Edit,
  Loader2,
  Pencil,
  Plus,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";

import IssueFilterBar from "@/components/projects/IssueFilterBar";
import { useDebounce } from "@/hooks/useDebounce";
import type { IssueFilters } from "@/types/issue";

interface ProjectDetailPageParams extends Record<string, string | undefined> {
  projectId: string;
}

const ProjectDetailPage = () => {
  const { projectId } = useParams<ProjectDetailPageParams>();
  const navigate = useNavigate();
  const { data: project, isLoading, isError, error, refetch } = useProject(projectId || "");
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [createIssueOpen, setCreateIssueOpen] = useState(false);
  const [filters, setFilters] = useState<Omit<IssueFilters, "search" | "limit" | "offset">>({});
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search, 300);
  const { data: issuesResponse, isLoading: issuesLoading } = useIssues(projectId, {
    ...filters,
    ...(debouncedSearch ? { search: debouncedSearch } : {}),
  });
  const issues = issuesResponse?.data ?? [];
  const PAGE_SIZE = 10;
  const [issuePage, setIssuePage] = useState(1);
  const totalIssuePages = Math.ceil(issues.length / PAGE_SIZE);
  const paginatedIssues = issues.slice((issuePage - 1) * PAGE_SIZE, issuePage * PAGE_SIZE);
  const handleFiltersChange = (newFilters: Omit<IssueFilters, "search" | "limit" | "offset">) => {
    setFilters(newFilters);
    setIssuePage(1);
  };
  const handleSearchChange = (newSearch: string) => {
    setSearch(newSearch);
    setIssuePage(1);
  };
  const getPageNumbers = (
    current: number,
    total: number
  ): { key: string; value: number | "ellipsis" }[] => {
    const pages: { key: string; value: number | "ellipsis" }[] = [];
    if (total <= 7) {
      for (let i = 1; i <= total; i++) pages.push({ key: `page-${i}`, value: i });
    } else {
      pages.push({ key: "page-1", value: 1 });
      if (current > 3) pages.push({ key: "ellipsis-start", value: "ellipsis" });
      for (let i = Math.max(2, current - 1); i <= Math.min(total - 1, current + 1); i++) {
        pages.push({ key: `page-${i}`, value: i });
      }
      if (current < total - 2) pages.push({ key: "ellipsis-end", value: "ellipsis" });
      pages.push({ key: `page-${total}`, value: total });
    }
    return pages;
  };
  const queryClient = useQueryClient();
  const updateStatusMutation = useMutation({
    mutationFn: ({ issueId, statusId }: { issueId: string; statusId: string }) =>
      issueService.update(issueId, { status_id: statusId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["issues", "list", projectId] });
    },
    onError: () => {
      toast.error("Failed to update issue status");
    },
  });
  const updateAssigneeMutation = useMutation({
    mutationFn: ({ issueId, assigneeId }: { issueId: string; assigneeId: string | null }) =>
      issueService.update(issueId, { assignee_id: assigneeId }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["issues", "list", projectId] });
    },
    onError: () => {
      toast.error("Failed to reassign issue");
    },
  });

  // Members tab state
  const [showRoleForm, setShowRoleForm] = useState(false);
  const [roleLabel, setRoleLabel] = useState("");
  const [canWriteIssuesRole, setCanWriteIssuesRole] = useState(false);
  const [canDeleteIssues, setCanDeleteIssues] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState("");
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [userSearch, setUserSearch] = useState("");

  // Role editing state
  const [editingRoleId, setEditingRoleId] = useState<string | null>(null);
  const [editRoleLabel, setEditRoleLabel] = useState("");
  const [editCanWrite, setEditCanWrite] = useState(false);
  const [editCanDelete, setEditCanDelete] = useState(false);

  // Members tab hooks
  const { data: currentUser } = useCurrentUser();
  const { data: projectRoles } = useProjectRoles(projectId || "");
  const { data: projectMembers } = useProjectMembers(projectId || "");
  const { data: allUsers } = useAllUsers();
  const createRole = useCreateRole(projectId || "");
  const addMember = useAddMember(projectId || "");
  const updateRoleMutation = useUpdateRole(projectId || "");
  const updateMemberRoleMutation = useUpdateMemberRole(projectId || "");

  // Check if current user is PM
  const isProjectManager = project && currentUser && project.owner_id === currentUser.id;

  // Find current user's member record
  const currentMember = projectMembers?.find((member) => member.user_id === currentUser?.id);

  // Check if current user can write issues
  const canWriteIssues =
    project?.owner_id === currentUser?.id || (currentMember?.role.can_write_issues ?? false);

  // Create user lookup map
  const userMap = useMemo(() => {
    const map = new Map<string, UserListItem>();
    if (allUsers) {
      for (const u of allUsers) {
        map.set(u.id, u);
      }
    }
    return map;
  }, [allUsers]);

  // Filter users for search
  const filteredUsers =
    allUsers?.filter(
      (user) =>
        (!userSearch ||
          user.username.toLowerCase().includes(userSearch.toLowerCase()) ||
          user.display_name?.toLowerCase().includes(userSearch.toLowerCase())) &&
        !projectMembers?.some((m) => m.user_id === user.id) &&
        user.id !== currentUser?.id
    ) ?? [];

  const deleteProject = useDeleteProject({
    onSuccess: () => {
      toast.success("Project deleted successfully");
      navigate("/");
    },
  });

  const handleDeleteProject = () => {
    if (projectId) {
      deleteProject.mutate(projectId, {
        onError: () => {
          toast.error("Failed to delete project");
        },
      });
    }
    setDeleteDialogOpen(false);
  };

  const startEditRole = (role: ProjectRole) => {
    setEditingRoleId(role.id);
    setEditRoleLabel(role.label);
    setEditCanWrite(role.can_write_issues);
    setEditCanDelete(role.can_delete_issues);
  };

  const handleCreateRole = () => {
    if (!roleLabel.trim()) {
      toast.error("Please fill in role name");
      return;
    }

    const derivedCode = roleLabel.trim().toUpperCase().replace(/\s+/g, "_");
    createRole.mutate(
      {
        code: derivedCode,
        label: roleLabel.trim(),
        can_write_issues: canWriteIssuesRole,
        can_delete_issues: canDeleteIssues,
      },
      {
        onSuccess: () => {
          toast.success("Role created");
          setRoleLabel("");
          setCanWriteIssuesRole(false);
          setCanDeleteIssues(false);
          setShowRoleForm(false);
        },
        onError: () => {
          toast.error("Failed to create role");
        },
      }
    );
  };

  const handleAddMember = () => {
    if (!selectedUserId || !selectedRoleId) {
      toast.error("Please select both user and role");
      return;
    }

    addMember.mutate(
      {
        user_id: selectedUserId,
        role_id: selectedRoleId,
      },
      {
        onSuccess: () => {
          toast.success("Member added");
          setSelectedUserId("");
          setSelectedRoleId("");
          setUserSearch("");
        },
        onError: () => {
          toast.error("Failed to add member");
        },
      }
    );
  };

  if (!projectId) {
    return (
      <PageWrapper>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="text-center space-y-6 bg-muted/30 rounded-lg border p-8 max-w-md">
            <div className="flex justify-center">
              <AlertCircle className="size-12 text-destructive" />
            </div>
            <div className="space-y-2">
              <h2 className="text-lg font-semibold text-foreground">Invalid Project</h2>
              <p className="text-sm text-muted-foreground">No project ID provided.</p>
            </div>
          </div>
        </div>
      </PageWrapper>
    );
  }

  if (isLoading) {
    return (
      <PageLoader
        messages={[
          "Loading project details...",
          "Fetching issues...",
          "Syncing team members...",
          "Preparing the board...",
          "Almost ready...",
        ]}
      />
    );
  }

  if (isError) {
    return (
      <PageWrapper>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="text-center space-y-6 bg-muted/30 rounded-lg border p-8 max-w-md">
            <div className="flex justify-center">
              <AlertCircle className="size-12 text-destructive" />
            </div>
            <div className="space-y-2">
              <h2 className="text-lg font-semibold text-foreground">Failed to load project</h2>
              <p className="text-sm text-muted-foreground">
                {error?.message || "Something went wrong. Please try again."}
              </p>
            </div>
            <Button onClick={() => refetch()} variant="outline" size="sm">
              Try Again
            </Button>
          </div>
        </div>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper>
      <div className="space-y-8">
        {/* Page Header */}
        <div className="space-y-6">
          {/* Back link */}
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors"
          >
            <ArrowLeft className="size-4" />
            Back to projects
          </Link>

          {/* Project name and actions */}
          <div className="flex items-start justify-between">
            <div className="space-y-3">
              <h1 className="font-display text-4xl font-normal text-foreground">{project?.name}</h1>

              {/* Meta row */}
              <div className="flex items-center gap-2 flex-wrap text-sm text-muted-foreground mt-1">
                <Badge className="bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400 font-mono text-xs">
                  {project?.key_prefix}
                </Badge>
                <span>·</span>
                <span>
                  Created by: {(() => {
                    const ownerUser = userMap.get(project?.owner_id ?? "");
                    return (
                      ownerUser?.display_name ??
                      ownerUser?.username ??
                      `${project?.owner_id?.slice(0, 8)}...`
                    );
                  })()}
                </span>
                <span>·</span>
                <span>
                  Created:{" "}
                  {project?.created_at &&
                    new Date(project.created_at).toLocaleDateString("en-US", {
                      year: "numeric",
                      month: "long",
                      day: "numeric",
                    })}
                </span>
                <span>·</span>
                <span>Issues: {project?.issue_seq}</span>
              </div>
            </div>

            {isProjectManager && (
              <div className="flex items-center gap-2">
                <Button
                  onClick={() => setEditDialogOpen(true)}
                  variant="outline"
                  size="sm"
                  className="flex items-center gap-2"
                >
                  <Edit className="size-4" />
                  Edit
                </Button>
                <Button
                  onClick={() => setDeleteDialogOpen(true)}
                  variant="destructive"
                  size="sm"
                  className="flex items-center gap-2"
                >
                  <Trash2 className="size-4" />
                  Delete
                </Button>
              </div>
            )}
          </div>
        </div>

        {/* Description Card */}
        <div className="bg-muted/30 rounded-lg border p-4">
          {project?.description ? (
            <p className="text-sm text-foreground leading-relaxed">{project.description}</p>
          ) : (
            <p className="text-sm text-muted-foreground italic">No description provided.</p>
          )}
        </div>

        {/* Tabs */}
        <Tabs defaultValue="issues" className="space-y-6">
          <TabsList className="grid w-full grid-cols-3 max-w-md">
            <TabsTrigger value="issues">Issues</TabsTrigger>
            <TabsTrigger value="members">Members</TabsTrigger>
            <TabsTrigger value="kanban">Kanban</TabsTrigger>
          </TabsList>

          <TabsContent value="issues" className="mt-4">
            <IssueFilterBar
              projectId={projectId}
              filters={filters}
              search={search}
              onFiltersChange={handleFiltersChange}
              onSearchChange={handleSearchChange}
              projectMembers={projectMembers}
              userMap={userMap}
            />

            <div className="flex items-center justify-between mb-4 mt-4">
              <p className="text-sm text-muted-foreground">
                {issues.length} {issues.length === 1 ? "issue" : "issues"}
              </p>
              {canWriteIssues && (
                <Button
                  size="sm"
                  className="bg-primary text-primary-foreground hover:bg-primary/90"
                  onClick={() => setCreateIssueOpen(true)}
                >
                  <Plus className="size-4 mr-2" />
                  Create Issue
                </Button>
              )}
            </div>

            {issuesLoading ? (
              <PageLoader
                messages={[
                  "Loading project details...",
                  "Fetching issues...",
                  "Syncing team members...",
                  "Preparing the board...",
                  "Almost ready...",
                ]}
              />
            ) : issues.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-center space-y-3">
                <CircleDot className="size-10 text-muted-foreground/40" />
                <p className="text-sm font-medium text-muted-foreground">No issues yet</p>
                <p className="text-xs text-muted-foreground/70">
                  Create the first issue to get started
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="space-y-2">
                  {paginatedIssues.map((issue) => (
                    <button
                      key={issue.id}
                      type="button"
                      className="flex items-center gap-3 p-3 rounded-lg border bg-card hover:bg-muted/40 cursor-pointer transition-colors w-full text-left"
                      onClick={() => navigate(`/projects/${projectId}/issues/${issue.id}`)}
                    >
                      <span
                        className="size-2 rounded-full shrink-0"
                        style={{ backgroundColor: issue.priority.color_hex }}
                      />
                      <span className="font-mono text-xs text-muted-foreground shrink-0">
                        {issue.issue_key ?? "—"}
                      </span>
                      <span className="text-sm font-medium flex-1 truncate">{issue.title}</span>
                      <span className="text-xs text-muted-foreground shrink-0">
                        {issue.status.label}
                      </span>
                    </button>
                  ))}
                </div>

                {totalIssuePages > 1 && (
                  <Pagination>
                    <PaginationContent>
                      <PaginationItem>
                        <PaginationPrevious
                          onClick={() => setIssuePage((p) => Math.max(1, p - 1))}
                          aria-disabled={issuePage === 1}
                          className={
                            issuePage === 1 ? "pointer-events-none opacity-50" : "cursor-pointer"
                          }
                        />
                      </PaginationItem>
                      {getPageNumbers(issuePage, totalIssuePages).map(({ key, value }) =>
                        value === "ellipsis" ? (
                          <PaginationItem key={key}>
                            <PaginationEllipsis />
                          </PaginationItem>
                        ) : (
                          <PaginationItem key={key}>
                            <PaginationLink
                              isActive={issuePage === value}
                              onClick={() => setIssuePage(value)}
                              className="cursor-pointer"
                            >
                              {value}
                            </PaginationLink>
                          </PaginationItem>
                        )
                      )}
                      <PaginationItem>
                        <PaginationNext
                          onClick={() => setIssuePage((p) => Math.min(totalIssuePages, p + 1))}
                          aria-disabled={issuePage === totalIssuePages}
                          className={
                            issuePage === totalIssuePages
                              ? "pointer-events-none opacity-50"
                              : "cursor-pointer"
                          }
                        />
                      </PaginationItem>
                    </PaginationContent>
                  </Pagination>
                )}
              </div>
            )}
          </TabsContent>

          <TabsContent value="members" className="space-y-6">
            {/* Section 1: Roles Management (PM only) */}
            {isProjectManager && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-foreground">Project Roles</h3>
                  <Button
                    onClick={() => setShowRoleForm(!showRoleForm)}
                    variant="outline"
                    size="sm"
                    className="flex items-center gap-2"
                  >
                    <Plus className="size-4" />
                    Create Role
                    {showRoleForm ? (
                      <ChevronUp className="size-4" />
                    ) : (
                      <ChevronDown className="size-4" />
                    )}
                  </Button>
                </div>

                {/* Create Role Form */}
                {showRoleForm && (
                  <div className="bg-white dark:bg-zinc-900 border border-gray-200 dark:border-zinc-700 rounded-xl p-4 shadow-sm dark:shadow-none space-y-4">
                    <div className="space-y-2">
                      <Label
                        htmlFor="role-label"
                        className="text-sm font-semibold text-gray-900 dark:text-zinc-100"
                      >
                        Role Name
                      </Label>
                      <Input
                        id="role-label"
                        placeholder="Role name (e.g. Developer)"
                        value={roleLabel}
                        onChange={(e) => setRoleLabel(e.target.value)}
                        className="h-10 bg-background dark:bg-zinc-800 dark:text-zinc-100 dark:border-zinc-700 border-border focus-visible:ring-amber-500 focus-visible:border-amber-500"
                      />
                    </div>

                    {/* Permissions */}
                    <div className="space-y-3">
                      <p className="text-sm font-semibold text-gray-900 dark:text-zinc-100 block">
                        Permissions
                      </p>
                      <div className="space-y-3 pl-1">
                        <label className="flex items-center gap-3 cursor-pointer text-sm">
                          <input
                            type="checkbox"
                            checked={canWriteIssuesRole}
                            onChange={(e) => setCanWriteIssuesRole(e.target.checked)}
                            className="rounded border-border text-amber-600 focus:ring-amber-500"
                          />
                          <Pencil className="size-4 text-muted-foreground" />
                          Can write issues
                        </label>
                        <label className="flex items-center gap-3 cursor-pointer text-sm">
                          <input
                            type="checkbox"
                            checked={canDeleteIssues}
                            onChange={(e) => setCanDeleteIssues(e.target.checked)}
                            className="rounded border-border text-amber-600 focus:ring-amber-500"
                          />
                          <X className="size-4 text-muted-foreground" />
                          Can delete issues
                        </label>
                      </div>
                    </div>

                    <Button
                      onClick={handleCreateRole}
                      disabled={createRole.isPending || !roleLabel.trim()}
                      className="bg-amber-600 hover:bg-amber-700 text-white"
                    >
                      {createRole.isPending ? (
                        <>
                          <Loader2 className="size-4 animate-spin mr-2" />
                          Creating...
                        </>
                      ) : (
                        "Create Role"
                      )}
                    </Button>
                  </div>
                )}

                {/* Existing Roles */}
                <div className="space-y-3">
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {projectRoles?.map((role) => (
                      <div
                        key={role.id}
                        className="bg-white dark:bg-zinc-900 border border-gray-200 dark:border-zinc-700 rounded-xl p-4 shadow-sm dark:shadow-none hover:shadow-md dark:hover:shadow-none transition-shadow"
                      >
                        <div className="flex items-center justify-between mb-3">
                          <h4 className="text-sm font-semibold text-gray-900 dark:text-zinc-100">
                            {role.label}
                          </h4>
                          {isProjectManager && (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => startEditRole(role)}
                              className="h-8 w-8 p-0"
                            >
                              <Edit className="size-4" />
                            </Button>
                          )}
                        </div>
                        <div className="flex flex-wrap gap-2">
                          {role.can_write_issues && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-green-50 dark:bg-green-900/30 text-green-700 dark:text-green-400 border border-green-200 dark:border-green-800">
                              Write
                            </span>
                          )}
                          {role.can_delete_issues && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400 border border-red-200 dark:border-red-800">
                              Delete
                            </span>
                          )}
                          {!role.can_write_issues && !role.can_delete_issues && (
                            <span className="text-xs text-zinc-500 dark:text-zinc-500 italic">
                              No permissions
                            </span>
                          )}
                        </div>
                        {editingRoleId === role.id && (
                          <div className="mt-3 pt-3 border-t space-y-3">
                            <Input
                              value={editRoleLabel}
                              onChange={(e) => setEditRoleLabel(e.target.value)}
                              placeholder="Role name"
                              className="h-9 text-sm dark:bg-zinc-800 dark:text-zinc-100 dark:border-zinc-700"
                            />
                            <div className="flex flex-col gap-2">
                              <label className="flex items-center gap-2 cursor-pointer text-sm">
                                <input
                                  type="checkbox"
                                  checked={editCanWrite}
                                  onChange={(e) => setEditCanWrite(e.target.checked)}
                                  className="rounded border-border text-amber-600 focus:ring-amber-500"
                                />
                                <Pencil className="size-3 text-muted-foreground" />
                                Can write issues
                              </label>
                              <label className="flex items-center gap-2 cursor-pointer text-sm">
                                <input
                                  type="checkbox"
                                  checked={editCanDelete}
                                  onChange={(e) => setEditCanDelete(e.target.checked)}
                                  className="rounded border-border text-amber-600 focus:ring-amber-500"
                                />
                                <X className="size-3 text-muted-foreground" />
                                Can delete issues
                              </label>
                            </div>
                            <div className="flex gap-2">
                              <Button
                                size="sm"
                                className="h-8 text-xs bg-amber-600 hover:bg-amber-700 text-white"
                                onClick={() => {
                                  updateRoleMutation.mutate({
                                    roleId: role.id,
                                    payload: {
                                      label: editRoleLabel,
                                      can_write_issues: editCanWrite,
                                      can_delete_issues: editCanDelete,
                                    },
                                  });
                                  setEditingRoleId(null);
                                }}
                              >
                                Save Changes
                              </Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                className="h-8 text-xs"
                                onClick={() => setEditingRoleId(null)}
                              >
                                Cancel
                              </Button>
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                  {(!projectRoles || projectRoles.length === 0) && (
                    <div className="flex flex-col items-center justify-center py-12 text-center space-y-3">
                      <Users className="size-10 text-muted-foreground/40" />
                      <p className="text-sm font-medium text-muted-foreground">
                        No roles created yet
                      </p>
                      <p className="text-xs text-muted-foreground/70">
                        Create your first project role to get started
                      </p>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Section 2: Members Management */}
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold text-foreground">Members</h3>
                <span className="text-sm text-muted-foreground">
                  {projectMembers?.length || 0} member{projectMembers?.length === 1 ? "" : "s"}
                </span>
              </div>

              {/* Add Member Form (PM only) */}
              {isProjectManager && (
                <div className="bg-white dark:bg-zinc-900 border border-gray-200 dark:border-zinc-700 rounded-xl p-4 shadow-sm dark:shadow-none space-y-4">
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label className="text-sm font-semibold text-gray-900 dark:text-zinc-100">
                        User
                      </Label>
                      <Select value={selectedUserId} onValueChange={setSelectedUserId}>
                        <SelectTrigger className="h-10 bg-background dark:bg-zinc-800 dark:text-zinc-100 dark:border-zinc-700 border-border focus:ring-amber-500 focus:border-amber-500">
                          <SelectValue placeholder="Select user" />
                        </SelectTrigger>
                        <SelectContent>
                          {filteredUsers.map((user) => (
                            <SelectItem key={user.id} value={user.id}>
                              {user.display_name || user.username}
                            </SelectItem>
                          ))}
                          {filteredUsers.length === 0 && (
                            <div className="py-2 px-3 text-sm text-muted-foreground">
                              No users found
                            </div>
                          )}
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label className="text-sm font-semibold text-gray-900 dark:text-zinc-100">
                        Role
                      </Label>
                      <Select value={selectedRoleId} onValueChange={setSelectedRoleId}>
                        <SelectTrigger className="h-10 bg-background dark:bg-zinc-800 dark:text-zinc-100 dark:border-zinc-700 border-border focus:ring-amber-500 focus:border-amber-500">
                          <SelectValue placeholder="Select role" />
                        </SelectTrigger>
                        <SelectContent>
                          {projectRoles?.map((role) => (
                            <SelectItem key={role.id} value={role.id}>
                              {role.label}
                            </SelectItem>
                          ))}
                          {(!projectRoles || projectRoles.length === 0) && (
                            <div className="py-2 px-3 text-sm text-muted-foreground">
                              No roles available
                            </div>
                          )}
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                  <Button
                    onClick={handleAddMember}
                    disabled={addMember.isPending || !selectedUserId || !selectedRoleId}
                    className="bg-amber-600 hover:bg-amber-700 text-white"
                  >
                    {addMember.isPending ? (
                      <>
                        <Loader2 className="size-4 animate-spin mr-2" />
                        Adding...
                      </>
                    ) : (
                      <>
                        <Plus className="size-4 mr-2" />
                        Add Member
                      </>
                    )}
                  </Button>
                </div>
              )}

              {/* Members List */}
              <div className="space-y-3">
                {projectMembers?.map((member) => {
                  const user = userMap.get(member.user_id);
                  const displayName =
                    user?.display_name || user?.username || `${member.user_id.slice(0, 8)}…`;
                  const initial = displayName.charAt(0).toUpperCase();
                  return (
                    <div
                      key={member.id}
                      className="bg-white dark:bg-zinc-900 border border-gray-200 dark:border-zinc-700 rounded-xl p-4 shadow-sm dark:shadow-none hover:shadow-md dark:hover:shadow-none transition-shadow flex items-center justify-between"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-amber-500 flex items-center justify-center text-white font-bold text-sm shrink-0">
                          {initial}
                        </div>
                        <div>
                          <p className="text-sm font-medium">{displayName}</p>
                          <p className="text-xs text-muted-foreground">{user?.username}</p>
                        </div>
                      </div>
                      <div className="flex flex-col gap-1 items-end">
                        <span className="text-xs px-2 py-0.5 rounded-full bg-muted font-mono">
                          {member.role.label}
                        </span>
                        {isProjectManager && member.user_id !== currentUser?.id && (
                          <Select
                            value={member.role.id}
                            onValueChange={(newRoleId) =>
                              updateMemberRoleMutation.mutate({
                                memberId: member.user_id,
                                payload: { role_id: newRoleId },
                              })
                            }
                          >
                            <SelectTrigger className="h-7 text-xs w-36 mt-1">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              {projectRoles?.map((role) => (
                                <SelectItem key={role.id} value={role.id} className="text-xs">
                                  {role.label}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        )}
                      </div>
                    </div>
                  );
                })}
                {(!projectMembers || projectMembers.length === 0) && (
                  <div className="flex flex-col items-center justify-center py-12 text-center space-y-3">
                    <Users className="size-10 text-muted-foreground/40" />
                    <p className="text-sm font-medium text-muted-foreground">No members yet</p>
                    <p className="text-xs text-muted-foreground/70">
                      {isProjectManager
                        ? "Add team members to get started"
                        : "This project has no members"}
                    </p>
                  </div>
                )}
              </div>
            </div>

            {/* Assignee Kanban */}
            <div className="space-y-4 pt-4 border-t">
              <h3 className="text-lg font-semibold text-foreground">Assignment Board</h3>
              <p className="text-sm text-muted-foreground">
                Drag issues between members to reassign them.
              </p>
              <AssigneeKanban
                projectId={projectId}
                members={projectMembers ?? []}
                userMap={userMap}
                readOnly={!isProjectManager}
                onAssigneeChange={(issueId, assigneeId) =>
                  updateAssigneeMutation.mutate({ issueId, assigneeId })
                }
              />
            </div>
          </TabsContent>

          <TabsContent value="kanban">
            <CustomKanban
              projectId={projectId || ""}
              readOnly={!canWriteIssues}
              onStatusChange={(issueId, statusId) =>
                updateStatusMutation.mutate({ issueId, statusId })
              }
            />
          </TabsContent>
        </Tabs>
      </div>

      {/* Edit Project Dialog */}
      {project && (
        <EditProjectDialog
          open={editDialogOpen}
          onOpenChange={setEditDialogOpen}
          project={project}
          onProjectUpdated={() => {
            toast.success("Project updated successfully");
          }}
        />
      )}

      {/* Delete Project Dialog */}
      <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Are you sure?</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this project? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDeleteProject}
              disabled={deleteProject.isPending}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {deleteProject.isPending ? (
                <>
                  <Loader2 className="size-4 animate-spin mr-2" />
                  Deleting...
                </>
              ) : (
                "Delete Project"
              )}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Create Issue Dialog */}
      {project && (
        <CreateIssueDialog
          open={createIssueOpen}
          onOpenChange={setCreateIssueOpen}
          projectId={projectId}
          onIssueCreated={(issue) => {
            toast.success(`Issue "${issue.title}" created`);
          }}
        />
      )}
    </PageWrapper>
  );
};

export default ProjectDetailPage;
