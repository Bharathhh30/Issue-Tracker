import CommentSection from "@/components/comments/CommentSection";
import IssueForm, { type IssueFormData } from "@/components/issues/IssueForm";
import PageWrapper from "@/components/motion/PageWrapper";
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
import { Label } from "@/components/ui/label";
import { PageLoader } from "@/components/ui/page-loader";
import { Separator } from "@/components/ui/separator";
import { useAllUsers } from "@/hooks/useAllUsers";
import { useCurrentUser } from "@/hooks/useCurrentUser";
import { useDeleteIssue } from "@/hooks/useDeleteIssue";
import { useIssue } from "@/hooks/useIssue";
import { useProject } from "@/hooks/useProject";
import { useProjectMembers } from "@/hooks/useProjectMembers";
import { useUpdateIssue } from "@/hooks/useUpdateIssue";
import { queryKeys } from "@/lib/queryKeys";
import { issueService } from "@/services/issue.service";
import type { UserListItem } from "@/types/project";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import MDEditor from "@uiw/react-md-editor";
import { format, parseISO } from "date-fns";
import {
  AlertCircle,
  ArrowLeft,
  Edit,
  Loader2,
  PanelRightClose,
  PanelRightOpen,
  Trash2,
} from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";

const IssueDetailPage = () => {
  const { projectId, issueId } = useParams<{
    projectId: string;
    issueId: string;
  }>();
  const navigate = useNavigate();
  const { resolvedTheme } = useTheme();
  const [isEditing, setIsEditing] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const queryClient = useQueryClient();

  const { data: issue, isLoading, isError, error } = useIssue(issueId ?? "");
  const { data: project } = useProject(projectId ?? "");
  const { data: members } = useProjectMembers(projectId ?? "");
  const { data: currentUser } = useCurrentUser();
  const { data: allUsers = [] } = useAllUsers();
  const [liveDescription, setLiveDescription] = useState(issue?.description ?? "");

  // Create user lookup map
  const userMap = useMemo(() => {
    const map = new Map<string, UserListItem>();
    for (const u of allUsers) map.set(u.id, u);
    return map;
  }, [allUsers]);

  // Derive current user permissions
  const currentMember = members?.find((m) => m.user_id === currentUser?.id);
  const canWriteIssues =
    project?.owner_id === currentUser?.id || (currentMember?.role.can_write_issues ?? false);
  const canDeleteIssues =
    project?.owner_id === currentUser?.id || (currentMember?.role.can_delete_issues ?? false);

  useEffect(() => {
    setLiveDescription(issue?.description ?? "");
  }, [issue?.description]);

  const updateIssue = useUpdateIssue(issueId ?? "", {
    onSuccess: () => {
      setIsEditing(false);
      toast.success("Issue updated successfully");
    },
  });

  const checkboxMutation = useMutation({
    mutationFn: ({ description }: { description: string }) =>
      issueService.update(issueId ?? "", { description }),
    onSuccess: (updated) => {
      queryClient.setQueryData(queryKeys.issues.detail(issueId ?? ""), updated);
    },
  });

  const deleteIssue = useDeleteIssue(issueId ?? "", {
    projectId: projectId ?? "",
    onSuccess: () => {
      toast.success("Issue deleted");
      navigate(`/projects/${projectId}`);
    },
  });

  const editDefaultValues = useMemo(() => {
    if (!issue) return undefined;
    return {
      title: issue.title,
      description: issue.description ?? "",
      status_id: issue.status.id,
      priority_id: issue.priority.id,
      assignee_id: issue.assignee_id ?? undefined,
      story_points: issue.story_points ?? undefined,
      due_date: issue.due_date ? parseISO(issue.due_date) : undefined,
      existing_tag_ids: issue.tags?.map((t) => t.id) ?? [],
      new_tags: [] as { name: string; color: string }[],
    };
  }, [issue]);

  const handleCheckboxToggle = (index: number) => {
    const regex = /- \[(x| )\]/gi;
    let count = 0;
    const newDescription = liveDescription.replace(regex, (match) => {
      if (count === index) {
        count++;
        return match.toLowerCase().includes("x") ? "- [ ]" : "- [x]";
      }
      count++;
      return match;
    });
    setLiveDescription(newDescription);
    checkboxMutation.mutate({ description: newDescription });
  };

  const handleFormSubmit = async (data: IssueFormData) => {
    await updateIssue.mutateAsync({
      title: data.title,
      description: data.description || null,
      status_id: data.status_id,
      priority_id: data.priority_id,
      assignee_id: data.assignee_id ?? null,
      story_points: data.story_points ?? null,
      due_date: data.due_date ? format(data.due_date, "yyyy-MM-dd") : null,
      existing_tag_ids: data.existing_tag_ids ?? [],
      new_tags: data.new_tags ?? [],
    });
    setIsEditing(false);
  };

  const handleDelete = () => {
    if (issueId) {
      deleteIssue.mutate();
    }
  };

  const formatDate = (dateString: string) => {
    try {
      return format(parseISO(dateString), "MMM d, yyyy");
    } catch {
      return dateString;
    }
  };

  if (isLoading) {
    return <PageLoader messages={["Loading issue...", "Fetching details...", "Almost ready..."]} />;
  }

  if (isError || !issue) {
    return (
      <PageWrapper className="flex flex-col items-center justify-center min-h-[400px] space-y-4">
        <AlertCircle className="size-12 text-destructive" />
        <div className="text-center">
          <h2 className="text-lg font-semibold text-foreground">Failed to load issue</h2>
          <p className="text-sm text-muted-foreground mt-1">
            {error?.message || "Something went wrong. Please try again."}
          </p>
        </div>
        <Button onClick={() => window.location.reload()} variant="outline">
          Try Again
        </Button>
      </PageWrapper>
    );
  }

  return (
    <PageWrapper className="space-y-6">
      {/* Back Link */}
      <Link
        to={`/projects/${projectId}`}
        className="inline-flex items-center text-sm text-muted-foreground hover:text-foreground transition-colors duration-150"
      >
        <ArrowLeft className="size-4 mr-1" />
        Back to issues
      </Link>

      {/* Header Row */}
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          {issue.issue_key && (
            <Badge className="bg-amber-100 text-amber-800 border-amber-200 font-mono text-xs px-2 py-1 dark:bg-amber-900/20 dark:text-amber-200 dark:border-amber-800">
              {issue.issue_key}
            </Badge>
          )}
          {!isEditing && (
            <h1 className="text-4xl font-display font-normal text-foreground leading-tight">
              {issue.title}
            </h1>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Sidebar Toggle */}
          <Button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            variant="ghost"
            size="sm"
            className="text-muted-foreground hover:text-foreground transition-colors duration-150"
          >
            {sidebarOpen ? (
              <PanelRightClose className="size-4" />
            ) : (
              <PanelRightOpen className="size-4" />
            )}
          </Button>

          {!isEditing && (
            <>
              {canWriteIssues && (
                <Button
                  onClick={() => setIsEditing(true)}
                  variant="outline"
                  className="border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 shadow-sm hover:shadow transition-all duration-150 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-750 dark:text-zinc-200"
                >
                  <Edit className="size-4 mr-2" />
                  Edit
                </Button>
              )}
              {canDeleteIssues && (
                <Button
                  onClick={() => setShowDeleteDialog(true)}
                  variant="destructive"
                  className="bg-red-600 hover:bg-red-700 text-white transition-all duration-150"
                >
                  <Trash2 className="size-4 mr-2" />
                  Delete
                </Button>
              )}
            </>
          )}
        </div>
      </div>

      {/* Layout */}
      {isEditing ? (
        <IssueForm
          key={issue.id}
          mode="edit"
          projectId={projectId ?? ""}
          defaultValues={editDefaultValues}
          onSubmit={handleFormSubmit}
          isPending={updateIssue.isPending}
          onCancel={() => setIsEditing(false)}
          submitLabel="Save Changes"
        />
      ) : (
        <div className="flex gap-6 items-start">
          {/* Main Content - Description */}
          <div className="flex-1 min-w-0 space-y-4">
            <div>
              <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase mb-3 block">
                Description
              </Label>
              <div className="bg-muted/30 rounded-lg border p-4">
                <div
                  data-color-mode={resolvedTheme === "dark" ? "dark" : "light"}
                  className="text-foreground [&_*]:text-foreground"
                >
                  {(() => {
                    const checkboxStates = [...liveDescription.matchAll(/- \[(x| )\]/gi)].map(
                      (m) => m[1].toLowerCase() === "x"
                    );
                    let cbIndex = 0;
                    return (
                      <MDEditor.Markdown
                        source={liveDescription || "_No description provided._"}
                        style={{ backgroundColor: "transparent" }}
                        components={{
                          input: (props) => {
                            if (props.type === "checkbox") {
                              const currentIndex = cbIndex++;
                              const isChecked = checkboxStates[currentIndex] ?? false;
                              return (
                                <input
                                  type="checkbox"
                                  checked={isChecked}
                                  onChange={() => {}}
                                  className="cursor-pointer accent-amber-500"
                                  onClick={(e) => {
                                    e.preventDefault();
                                    handleCheckboxToggle(currentIndex);
                                  }}
                                />
                              );
                            }
                            return <input {...props} />;
                          },
                        }}
                      />
                    );
                  })()}
                </div>
              </div>
            </div>

            {/* ── Comments ───────────────────────────────────────── */}
            <Separator className="my-2" />
            <CommentSection issueId={issueId ?? ""} />
          </div>

          {/* Sidebar - Metadata */}
          {sidebarOpen && (
            <div className="w-80 shrink-0 sticky top-6">
              <div className="bg-white border border-zinc-200 rounded-2xl p-6 shadow-[0_1px_4px_rgba(0,0,0,0.06)] dark:bg-zinc-900 dark:border-zinc-800 dark:shadow-none">
                {/* Status */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Status</span>
                  <Badge variant="secondary" className="text-xs font-medium">
                    {issue.status.label}
                  </Badge>
                </div>

                <Separator />

                {/* Priority */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Priority</span>
                  <div className="flex items-center gap-1.5">
                    <span
                      className="size-2 rounded-full shrink-0"
                      style={{ backgroundColor: issue.priority.color_hex }}
                    />
                    <span className="text-sm font-medium">{issue.priority.label}</span>
                  </div>
                </div>

                <Separator />

                {/* Reporter */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Reporter</span>
                  <span className="text-sm">
                    {userMap.get(issue.reporter_id)?.display_name ||
                      userMap.get(issue.reporter_id)?.username ||
                      `${issue.reporter_id.slice(0, 8)}…`}
                  </span>
                </div>

                <Separator />

                {/* Assignee */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Assignee</span>
                  <span className="text-sm">
                    {issue.assignee_id ? (
                      userMap.get(issue.assignee_id)?.display_name ||
                      userMap.get(issue.assignee_id)?.username ||
                      `${issue.assignee_id.slice(0, 8)}…`
                    ) : (
                      <span className="text-muted-foreground italic">Unassigned</span>
                    )}
                  </span>
                </div>

                {/* Tags */}
                {issue.tags && issue.tags.length > 0 && (
                  <>
                    <Separator />
                    <div className="py-2">
                      <span className="text-xs text-muted-foreground block mb-2">Tags</span>
                      <div className="flex flex-wrap gap-1.5">
                        {issue.tags.map((tag) => (
                          <span
                            key={tag.id}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium text-white"
                            style={{ backgroundColor: tag.color }}
                          >
                            {tag.name}
                          </span>
                        ))}
                      </div>
                    </div>
                  </>
                )}

                <Separator />

                {/* Story Points */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Story Points</span>
                  <span className="text-sm font-medium">
                    {issue.story_points ?? <span className="text-muted-foreground">—</span>}
                  </span>
                </div>

                <Separator />

                {/* Due Date */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Due Date</span>
                  <span className="text-sm">
                    {issue.due_date ? (
                      formatDate(issue.due_date)
                    ) : (
                      <span className="text-muted-foreground italic">No due date</span>
                    )}
                  </span>
                </div>

                <Separator />

                {/* Created */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Created</span>
                  <span className="text-sm text-muted-foreground">
                    {formatDate(issue.created_at)}
                  </span>
                </div>

                <Separator />

                {/* Updated */}
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Updated</span>
                  <span className="text-sm text-muted-foreground">
                    {formatDate(issue.updated_at)}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={showDeleteDialog} onOpenChange={setShowDeleteDialog}>
        <AlertDialogContent className="bg-white border border-zinc-200 rounded-2xl shadow-[0_4px_16px_rgba(0,0,0,0.10)] dark:bg-zinc-900 dark:border-zinc-800 dark:shadow-none">
          <AlertDialogHeader>
            <AlertDialogTitle className="text-lg font-semibold text-foreground">
              Delete Issue
            </AlertDialogTitle>
            <AlertDialogDescription className="text-sm text-muted-foreground">
              Are you sure you want to delete this issue? This action cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 shadow-sm hover:shadow transition-all duration-150 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-750 dark:text-zinc-200">
              Cancel
            </AlertDialogCancel>
            <AlertDialogAction
              onClick={handleDelete}
              disabled={deleteIssue.isPending}
              className="bg-red-600 hover:bg-red-700 text-white transition-all duration-150"
            >
              {deleteIssue.isPending && <Loader2 className="size-4 animate-spin mr-2" />}
              Delete Issue
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </PageWrapper>
  );
};

export default IssueDetailPage;
