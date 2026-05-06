import IssueForm, { type IssueFormData } from "@/components/issues/IssueForm";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { MultiStepLoader } from "@/components/ui/multi-step-loader";
import { useCreateIssue } from "@/hooks/useCreateIssue";
import type { CreateIssuePayload, Issue } from "@/types/issue";
import { format } from "date-fns";
import { useState } from "react";

const loadingStates = [
  { text: "Validating issue details..." },
  { text: "Setting status and priority..." },
  { text: "Assigning to team member..." },
  { text: "Creating the issue..." },
  { text: "Issue created!" },
];

const STEP_DURATION = 900;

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
  const [creating, setCreating] = useState(false);

  const { mutateAsync } = useCreateIssue();

  const handleSubmit = async (data: IssueFormData) => {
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

    try {
      setCreating(true);
      const issue = await mutateAsync(payload);
      setTimeout(
        () => {
          setCreating(false);
          onIssueCreated?.(issue);
          onOpenChange(false);
        },
        loadingStates.length * STEP_DURATION - 500
      );
    } catch (error) {
      setCreating(false);
      throw error;
    }
  };

  return (
    <>
      <MultiStepLoader
        loadingStates={loadingStates}
        loading={creating}
        duration={STEP_DURATION}
        loop={false}
      />
      <Dialog open={open} onOpenChange={creating ? undefined : onOpenChange}>
        <DialogContent className="flex flex-col gap-0 p-0 sm:max-w-2xl max-h-[90vh] overflow-hidden">
          <div className="px-6 pt-6 pb-4 border-b border-border shrink-0">
            <DialogTitle>Create Issue</DialogTitle>
          </div>
          <div className="overflow-y-auto flex-1 px-6 py-4">
            <IssueForm
              mode="create"
              projectId={projectId}
              onSubmit={handleSubmit}
              isPending={creating}
              onCancel={() => onOpenChange(false)}
              submitLabel="Create Issue"
            />
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
};
export default CreateIssueDialog;
