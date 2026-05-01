import PageWrapper from "@/components/motion/PageWrapper";
import EditProjectDialog from "@/components/projects/EditProjectDialog";
import { Button } from "@/components/ui/button";
import { useProject } from "@/hooks/useProject";
import { AlertCircle, Edit, Folder, Loader2 } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";

interface ProjectDetailPageParams {
  projectId: string;
}

const ProjectDetailPage = () => {
  const { projectId } = useParams<ProjectDetailPageParams>();
  const { data: project, isLoading, isError, error, refetch } = useProject(projectId || "");
  const [editDialogOpen, setEditDialogOpen] = useState(false);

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
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Folder className="size-8 text-muted-foreground" />
            <div>
              <h1 className="text-2xl font-semibold text-foreground">Project Detail</h1>
              <p className="text-sm text-muted-foreground">
                Raw API Response for Project ID: <span className="font-mono">{projectId}</span>
              </p>
            </div>
          </div>

          {project && (
            <Button
              onClick={() => setEditDialogOpen(true)}
              variant="outline"
              size="sm"
              className="flex items-center gap-2"
            >
              <Edit className="size-4" />
              Edit Project
            </Button>
          )}
        </div>

        {/* Raw JSON Display */}
        <div className="bg-muted/30 rounded-lg border p-6">
          <h2 className="text-lg font-semibold text-foreground mb-4">Raw Project Data</h2>
          <pre className="text-sm text-muted-foreground overflow-auto whitespace-pre-wrap font-mono">
            {JSON.stringify(project, null, 2)}
          </pre>
        </div>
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
    </PageWrapper>
  );
};

export default ProjectDetailPage;
