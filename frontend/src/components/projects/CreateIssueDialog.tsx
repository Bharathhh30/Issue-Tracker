import IssueForm, { type IssueFormData } from "@/components/issues/IssueForm";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { useCreateIssue } from "@/hooks/useCreateIssue";
import type { CreateIssuePayload, Issue } from "@/types/issue";
import { format } from "date-fns";

interface CreateIssueDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  onIssueCreated?: (issue: Issue) => void;
}

const CreateIssueDialog = ({
  open,
  onOpenChange,
  projectId,
  onIssueCreated,
}: CreateIssueDialogProps) => {
  const { mutateAsync, isPending } = useCreateIssue({
    onSuccess: (issue) => {
      onIssueCreated?.(issue);
      onOpenChange(false);
    },
  });

  const handleSubmit = async (data: IssueFormData) => {
    try {
      const payload: CreateIssuePayload = {
        project_id: projectId,
        title: data.title,
        description: data.description || null,
        status_id: data.status_id,
        priority_id: data.priority_id,
        assignee_id: data.assignee_id ?? null,
        due_date: data.due_date ? format(data.due_date, "yyyy-MM-dd") : null,
        story_points: data.story_points ?? null,
        existing_tag_ids: data.existing_tag_ids ?? [],
        new_tags: data.new_tags ?? [],
      };

      await mutateAsync(payload);
    } catch (error) {
      console.error("Failed to create issue:", error);
      // Error handling is managed by TanStack Query
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="flex flex-col gap-0 p-0 sm:max-w-2xl max-h-[90vh] overflow-hidden">
        <div className="px-6 pt-6 pb-4 border-b border-border shrink-0">
          <DialogTitle>Create Issue</DialogTitle>
        </div>
        <div className="overflow-y-auto flex-1 px-6 py-4">
          <IssueForm
            mode="create"
            projectId={projectId}
            onSubmit={handleSubmit}
            isPending={isPending}
            onCancel={() => onOpenChange(false)}
            submitLabel="Create Issue"
          />
        </div>
      </DialogContent>
    </Dialog>
  );
};
export default CreateIssueDialog;
