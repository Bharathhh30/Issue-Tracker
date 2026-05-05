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
import { useUser } from "@/hooks/useUser";
import type { UserListItem } from "@/types/project";
import {
  AlertCircle,
  ArrowLeft,
  ChevronDown,
  ChevronUp,
  CircleDot,
  Edit,
  Loader2,
  Plus,
  Settings,
  Trash2,
  Users,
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
  const { data: owner } = useUser(project?.owner_id ?? "");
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
  const allIssues = issuesResponse?.data ?? [];
  const issues = filters.tag_ids?.length
    ? allIssues.filter((issue) =>
        filters.tag_ids?.some((tagId) => issue.tags.some((t) => t.id === tagId))
      )
    : allIssues;

  // Members tab state
  const [showRoleForm, setShowRoleForm] = useState(false);
  const [roleCode, setRoleCode] = useState("");
  const [roleLabel, setRoleLabel] = useState("");
  const [selectedUserId, setSelectedUserId] = useState("");
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [userSearch, setUserSearch] = useState("");

  // Members tab hooks
  const { data: currentUser } = useCurrentUser();
  const { data: projectRoles } = useProjectRoles(projectId || "");
  const { data: projectMembers } = useProjectMembers(projectId || "");
  const { data: allUsers } = useAllUsers();
  const createRole = useCreateRole(projectId || "");
  const addMember = useAddMember(projectId || "");

  // Check if current user is PM
  const isProjectManager = project && currentUser && project.owner_id === currentUser.id;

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
        !userSearch ||
        user.username.toLowerCase().includes(userSearch.toLowerCase()) ||
        user.display_name?.toLowerCase().includes(userSearch.toLowerCase())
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

  const handleCreateRole = () => {
    if (!roleCode.trim() || !roleLabel.trim()) {
      toast.error("Please fill in both role code and label");
      return;
    }

    createRole.mutate(
      {
        code: roleCode.toUpperCase().replace(/\s+/g, "_"),
        label: roleLabel.trim(),
      },
      {
        onSuccess: () => {
          toast.success("Role created");
          setRoleCode("");
          setRoleLabel("");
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
      <PageWrapper>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="text-center space-y-6">
            <Loader2 className="size-8 animate-spin text-muted-foreground mx-auto" />
            <p className="text-sm text-muted-foreground">Loading project...</p>
          </div>
        </div>
      </PageWrapper>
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
            Projects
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
                  Created by:{" "}
                  {owner?.display_name ?? owner?.username ?? `${project?.owner_id?.slice(0, 8)}...`}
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

            {project && (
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
            <TabsTrigger value="settings">Settings</TabsTrigger>
          </TabsList>

          <TabsContent value="issues" className="mt-4">
            <IssueFilterBar
              projectId={projectId}
              filters={filters}
              search={search}
              onFiltersChange={setFilters}
              onSearchChange={setSearch}
            />

            <div className="flex items-center justify-between mb-4 mt-4">
              <p className="text-sm text-muted-foreground">
                {issues.length} {issues.length === 1 ? "issue" : "issues"}
              </p>
              <Button
                size="sm"
                className="bg-primary text-primary-foreground hover:bg-primary/90"
                onClick={() => setCreateIssueOpen(true)}
              >
                <Plus className="size-4 mr-2" />
                Create Issue
              </Button>
            </div>

            {issuesLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="size-6 animate-spin text-muted-foreground" />
              </div>
            ) : issues.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-16 text-center space-y-3">
                <CircleDot className="size-10 text-muted-foreground/40" />
                <p className="text-sm font-medium text-muted-foreground">No issues yet</p>
                <p className="text-xs text-muted-foreground/70">
                  Create the first issue to get started
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                {issues.map((issue) => (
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
                  <div className="bg-muted/30 rounded-lg border p-4 space-y-4">
                    <div className="grid grid-cols-2 gap-3">
                      <div className="space-y-2">
                        <Label
                          htmlFor="role-code"
                          className="text-xs font-medium text-muted-foreground tracking-wide uppercase"
                        >
                          Role Code
                        </Label>
                        <Input
                          id="role-code"
                          placeholder="e.g. DEVELOPER"
                          value={roleCode}
                          onChange={(e) =>
                            setRoleCode(e.target.value.toUpperCase().replace(/\s+/g, "_"))
                          }
                          className="h-10 bg-background border-border focus-visible:ring-amber-500 focus-visible:border-amber-500"
                        />
                      </div>
                      <div className="space-y-2">
                        <Label
                          htmlFor="role-label"
                          className="text-xs font-medium text-muted-foreground tracking-wide uppercase"
                        >
                          Role Label
                        </Label>
                        <Input
                          id="role-label"
                          placeholder="e.g. Developer"
                          value={roleLabel}
                          onChange={(e) => setRoleLabel(e.target.value)}
                          className="h-10 bg-background border-border focus-visible:ring-amber-500 focus-visible:border-amber-500"
                        />
                      </div>
                    </div>
                    <Button
                      onClick={handleCreateRole}
                      disabled={createRole.isPending || !roleCode.trim() || !roleLabel.trim()}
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
                <div className="space-y-2">
                  <div className="flex flex-wrap gap-2">
                    {projectRoles?.map((role) => (
                      <span
                        key={role.id}
                        className="px-2 py-1 rounded border border-border text-xs font-mono bg-card"
                      >
                        {role.label} <span className="text-muted-foreground">({role.code})</span>
                      </span>
                    ))}
                    {(!projectRoles || projectRoles.length === 0) && (
                      <p className="text-sm text-muted-foreground">No roles created yet</p>
                    )}
                  </div>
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
                <div className="bg-muted/30 rounded-lg border p-4 space-y-4">
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label className="text-xs font-medium text-muted-foreground tracking-wide uppercase">
                        User
                      </Label>
                      <Select value={selectedUserId} onValueChange={setSelectedUserId}>
                        <SelectTrigger className="h-10 bg-background border-border focus:ring-amber-500 focus:border-amber-500">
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
                      <Label className="text-xs font-medium text-muted-foreground tracking-wide uppercase">
                        Role
                      </Label>
                      <Select value={selectedRoleId} onValueChange={setSelectedRoleId}>
                        <SelectTrigger className="h-10 bg-background border-border focus:ring-amber-500 focus:border-amber-500">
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
                      className="flex items-center justify-between p-3 rounded-lg border bg-card"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-amber-500 flex items-center justify-center text-white font-bold text-sm shrink-0">
                          {initial}
                        </div>
                        <div>
                          <p className="text-sm font-medium">{displayName}</p>
                          <p className="text-xs text-muted-foreground">{member.role.label}</p>
                        </div>
                      </div>
                      <span className="text-xs px-2 py-0.5 rounded-full bg-muted font-mono">
                        {member.role.code}
                      </span>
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
          </TabsContent>

          <TabsContent value="settings" className="space-y-6">
            <h2 className="text-lg font-semibold text-foreground">Settings</h2>

            {/* Empty state */}
            <div className="flex flex-col items-center justify-center py-16 text-center space-y-6">
              <div className="flex justify-center">
                <Settings className="size-12 text-muted-foreground" />
              </div>
              <div className="space-y-2">
                <h3 className="text-base font-semibold text-foreground">
                  Project settings coming soon
                </h3>
                <p className="text-sm text-muted-foreground max-w-md">
                  Advanced project configuration options will be available in a future update.
                </p>
              </div>
            </div>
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
