import PageWrapper from "@/components/motion/PageWrapper";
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useDeleteProject } from "@/hooks/useDeleteProject";
import { useProject } from "@/hooks/useProject";
import { useUser } from "@/hooks/useUser";
import {
  AlertCircle,
  ArrowLeft,
  CircleDot,
  Edit,
  FileQuestion,
  Loader2,
  Settings,
  Trash2,
  Users,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";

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

          <TabsContent value="issues" className="space-y-6">
            {/* Toolbar */}
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-foreground">Issues</h2>
              <Button disabled className="flex items-center gap-2">
                <CircleDot className="size-4" />
                Create Issue
                <span className="sr-only">Coming soon</span>
              </Button>
            </div>

            {/* Empty state */}
            <div className="flex flex-col items-center justify-center py-16 text-center space-y-6">
              <div className="flex justify-center">
                <FileQuestion className="size-12 text-muted-foreground" />
              </div>
              <div className="space-y-2">
                <h3 className="text-base font-semibold text-foreground">No issues yet</h3>
                <p className="text-sm text-muted-foreground max-w-md">
                  Create the first issue to get started tracking work for this project.
                </p>
              </div>
            </div>
          </TabsContent>

          <TabsContent value="members" className="space-y-6">
            <h2 className="text-lg font-semibold text-foreground">Members</h2>

            {/* Empty state */}
            <div className="flex flex-col items-center justify-center py-16 text-center space-y-6">
              <div className="flex justify-center">
                <Users className="size-12 text-muted-foreground" />
              </div>
              <div className="space-y-2">
                <h3 className="text-base font-semibold text-foreground">
                  Members management coming soon
                </h3>
                <p className="text-sm text-muted-foreground max-w-md">
                  Team collaboration features will be available in a future update.
                </p>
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
    </PageWrapper>
  );
};

export default ProjectDetailPage;
