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
import { Calendar } from "@/components/ui/calendar";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { useDeleteIssue } from "@/hooks/useDeleteIssue";
import { useIssue } from "@/hooks/useIssue";
import { useIssuePriorities } from "@/hooks/useIssuePriorities";
import { useIssueStatuses } from "@/hooks/useIssueStatuses";
import { useUpdateIssue } from "@/hooks/useUpdateIssue";
import { queryKeys } from "@/lib/queryKeys";
import { cn } from "@/lib/utils";
import { issueService } from "@/services/issue.service";
import type { UpdateIssuePayload } from "@/types/issue";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import MDEditor from "@uiw/react-md-editor";
import { format, parseISO } from "date-fns";
import {
  AlertCircle,
  ArrowLeft,
  Calendar as CalendarIcon,
  Edit,
  Loader2,
  PanelRightClose,
  PanelRightOpen,
  Trash2,
} from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";

interface EditFormData {
  title: string;
  description: string;
  status_id: string;
  priority_id: string;
  story_points: number | undefined;
  due_date: Date | undefined;
}

const IssueDetailPage = () => {
  const { projectId, issueId } = useParams<{ projectId: string; issueId: string }>();
  const navigate = useNavigate();
  const { resolvedTheme } = useTheme();
  const [isEditing, setIsEditing] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [formData, setFormData] = useState<EditFormData>({
    title: "",
    description: "",
    status_id: "",
    priority_id: "",
    story_points: undefined,
    due_date: undefined,
  });
  const queryClient = useQueryClient();

  const { data: issue, isLoading, isError, error } = useIssue(issueId ?? "");
  const [liveDescription, setLiveDescription] = useState(issue?.description ?? "");

  useEffect(() => {
    setLiveDescription(issue?.description ?? "");
  }, [issue?.description]);
  const { data: statuses = [] } = useIssueStatuses();
  const { data: priorities = [] } = useIssuePriorities();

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

  const handleEdit = () => {
    if (issue) {
      setFormData({
        title: issue.title,
        description: issue.description ?? "",
        status_id: issue.status.id,
        priority_id: issue.priority.id,
        story_points: issue.story_points ?? undefined,
        due_date: issue.due_date ? parseISO(issue.due_date) : undefined,
      });
      setIsEditing(true);
    }
  };

  const handleCancel = () => {
    setIsEditing(false);
    setFormData({
      title: "",
      description: "",
      status_id: "",
      priority_id: "",
      story_points: undefined,
      due_date: undefined,
    });
  };

  const handleSave = () => {
    if (!issue || !issueId) return;

    const payload: UpdateIssuePayload = {};

    if (formData.title !== issue.title) payload.title = formData.title;
    if (formData.description !== (issue.description ?? "")) {
      payload.description = formData.description || null;
    }
    if (formData.status_id !== issue.status.id) payload.status_id = formData.status_id;
    if (formData.priority_id !== issue.priority.id) payload.priority_id = formData.priority_id;
    if (formData.story_points !== issue.story_points) {
      payload.story_points = formData.story_points ?? null;
    }
    if (formData.due_date !== (issue.due_date ? parseISO(issue.due_date) : undefined)) {
      payload.due_date = formData.due_date ? format(formData.due_date, "yyyy-MM-dd") : null;
    }

    // Only update if there are changes
    if (Object.keys(payload).length === 0) {
      setIsEditing(false);
      return;
    }

    updateIssue.mutate(payload);
  };

  const handleDelete = () => {
    if (issueId) {
      deleteIssue.mutate(issueId);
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
    return (
      <PageWrapper className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="size-8 animate-spin text-muted-foreground" />
      </PageWrapper>
    );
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
        Back to project
      </Link>

      {/* Header Row */}
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          {issue.issue_key && (
            <Badge className="bg-amber-100 text-amber-800 border-amber-200 font-mono text-xs px-2 py-1 dark:bg-amber-900/20 dark:text-amber-200 dark:border-amber-800">
              {issue.issue_key}
            </Badge>
          )}
          {isEditing ? (
            <div className="space-y-2">
              <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                Title
              </Label>
              <Input
                value={formData.title}
                onChange={(e) => setFormData((prev) => ({ ...prev, title: e.target.value }))}
                className="text-2xl font-display h-12 bg-zinc-50 border-zinc-200 focus-visible:ring-amber-500 focus-visible:border-amber-500 transition-all duration-150 dark:bg-zinc-800 dark:border-zinc-700"
                placeholder="Enter issue title..."
              />
            </div>
          ) : (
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

          {isEditing ? (
            <>
              <Button
                onClick={handleSave}
                disabled={updateIssue.isPending}
                className="bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md transition-all duration-150 hover:scale-[1.02] active:scale-[0.98]"
              >
                {updateIssue.isPending && <Loader2 className="size-4 animate-spin mr-2" />}
                Save
              </Button>
              <Button
                onClick={handleCancel}
                variant="outline"
                disabled={updateIssue.isPending}
                className="border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 shadow-sm hover:shadow transition-all duration-150 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-750 dark:text-zinc-200"
              >
                Cancel
              </Button>
            </>
          ) : (
            <>
              <Button
                onClick={handleEdit}
                variant="outline"
                className="border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 shadow-sm hover:shadow transition-all duration-150 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-750 dark:text-zinc-200"
              >
                <Edit className="size-4 mr-2" />
                Edit
              </Button>
              <Button
                onClick={() => setShowDeleteDialog(true)}
                variant="destructive"
                className="bg-red-600 hover:bg-red-700 text-white transition-all duration-150"
              >
                <Trash2 className="size-4 mr-2" />
                Delete
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Layout */}
      <div className="flex gap-6 items-start">
        {/* Main Content - Description */}
        <div className="flex-1 min-w-0 space-y-4">
          <div>
            <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase mb-3 block">
              Description
            </Label>
            {isEditing ? (
              <div data-color-mode={resolvedTheme === "dark" ? "dark" : "light"}>
                <MDEditor
                  value={formData.description}
                  onChange={(val) => setFormData((prev) => ({ ...prev, description: val ?? "" }))}
                  preview="live"
                  height={300}
                  data-color-mode={resolvedTheme === "dark" ? "dark" : "light"}
                />
              </div>
            ) : (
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
            )}
          </div>
        </div>

        {/* Sidebar - Metadata */}
        {sidebarOpen && (
          <div className="w-80 shrink-0 sticky top-6">
            <div className="bg-white border border-zinc-200 rounded-2xl p-6 shadow-[0_1px_4px_rgba(0,0,0,0.06)] dark:bg-zinc-900 dark:border-zinc-800 dark:shadow-none">
              {/* Status */}
              {isEditing ? (
                <div className="space-y-2 py-2">
                  <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                    Status
                  </Label>
                  <Select
                    value={formData.status_id}
                    onValueChange={(value) =>
                      setFormData((prev) => ({ ...prev, status_id: value }))
                    }
                  >
                    <SelectTrigger className="h-9 bg-zinc-50 border-zinc-200 focus:ring-amber-500 focus:border-amber-500 dark:bg-zinc-800 dark:border-zinc-700">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {statuses.map((status) => (
                        <SelectItem key={status.id} value={status.id}>
                          {status.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              ) : (
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Status</span>
                  <Badge variant="secondary" className="text-xs font-medium">
                    {issue.status.label}
                  </Badge>
                </div>
              )}

              <Separator />

              {/* Priority */}
              {isEditing ? (
                <div className="space-y-2 py-2">
                  <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                    Priority
                  </Label>
                  <Select
                    value={formData.priority_id}
                    onValueChange={(value) =>
                      setFormData((prev) => ({ ...prev, priority_id: value }))
                    }
                  >
                    <SelectTrigger className="h-9 bg-zinc-50 border-zinc-200 focus:ring-amber-500 focus:border-amber-500 dark:bg-zinc-800 dark:border-zinc-700">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {priorities.map((priority) => (
                        <SelectItem key={priority.id} value={priority.id}>
                          <div className="flex items-center gap-2">
                            <span
                              className="size-2 rounded-full inline-block shrink-0"
                              style={{ backgroundColor: priority.color_hex }}
                            />
                            {priority.label}
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              ) : (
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
              )}

              <Separator />

              {/* Reporter */}
              <div className="flex items-center justify-between py-2">
                <span className="text-xs text-muted-foreground">Reporter</span>
                <span className="text-sm font-mono text-muted-foreground">
                  {issue.reporter_id.slice(0, 8)}…
                </span>
              </div>

              <Separator />

              {/* Assignee */}
              <div className="flex items-center justify-between py-2">
                <span className="text-xs text-muted-foreground">Assignee</span>
                <span className="text-sm">
                  {issue.assignee_id ? (
                    <span className="font-mono text-muted-foreground">
                      {issue.assignee_id.slice(0, 8)}…
                    </span>
                  ) : (
                    <span className="text-muted-foreground italic">Unassigned</span>
                  )}
                </span>
              </div>

              <Separator />

              {/* Story Points */}
              {isEditing ? (
                <div className="space-y-2 py-2">
                  <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                    Story Points
                  </Label>
                  <Select
                    value={formData.story_points?.toString() ?? "none"}
                    onValueChange={(value) =>
                      setFormData((prev) => ({
                        ...prev,
                        story_points: value === "none" ? undefined : Number.parseInt(value),
                      }))
                    }
                  >
                    <SelectTrigger className="h-9 bg-zinc-50 border-zinc-200 focus:ring-amber-500 focus:border-amber-500 dark:bg-zinc-800 dark:border-zinc-700">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">None</SelectItem>
                      <SelectItem value="1">1</SelectItem>
                      <SelectItem value="2">2</SelectItem>
                      <SelectItem value="3">3</SelectItem>
                      <SelectItem value="5">5</SelectItem>
                      <SelectItem value="8">8</SelectItem>
                      <SelectItem value="13">13</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              ) : (
                <div className="flex items-center justify-between py-2">
                  <span className="text-xs text-muted-foreground">Story Points</span>
                  <span className="text-sm font-medium">
                    {issue.story_points ?? <span className="text-muted-foreground">—</span>}
                  </span>
                </div>
              )}

              <Separator />

              {/* Due Date */}
              {isEditing ? (
                <div className="space-y-2 py-2">
                  <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                    Due Date
                  </Label>
                  <Popover>
                    <PopoverTrigger asChild>
                      <Button
                        variant="outline"
                        className={cn(
                          "w-full justify-start text-left font-normal h-9 bg-zinc-50 border-zinc-200 focus-visible:ring-amber-500 focus-visible:border-amber-500 transition-all duration-150 dark:bg-zinc-800 dark:border-zinc-700",
                          !formData.due_date && "text-muted-foreground"
                        )}
                      >
                        <CalendarIcon className="mr-2 size-4" />
                        {formData.due_date ? format(formData.due_date, "PPP") : "Pick a date"}
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-3" align="start">
                      <Calendar
                        mode="single"
                        selected={formData.due_date}
                        onSelect={(date) => setFormData((prev) => ({ ...prev, due_date: date }))}
                        initialFocus
                      />
                    </PopoverContent>
                  </Popover>
                </div>
              ) : (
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
              )}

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
