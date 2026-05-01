"use client";

import PageWrapper from "@/components/motion/PageWrapper";
import StaggerItem from "@/components/motion/StaggerItem";
import StaggerList from "@/components/motion/StaggerList";
import CreateProjectDialog from "@/components/projects/CreateProjectDialog";
import EmptyProjectsState from "@/components/projects/EmptyProjectsState";
import ProjectCard from "@/components/projects/ProjectCard";
import { Button } from "@/components/ui/button";
import { useProjects } from "@/hooks/useProjects";
import type { Project } from "@/types/project";
import { AlertCircle, Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

const HomePage = () => {
  const { data: projects, isError, error, refetch } = useProjects();
  const navigate = useNavigate();
  const [dialogOpen, setDialogOpen] = useState(false);

  const handleProjectCreated = (project: Project) => {
    toast.success("Project created successfully");
    navigate(`/projects/${project.id}`);
  };

  const renderContent = () => {
    // Error state - only show if there's an actual error
    if (isError) {
      return (
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="text-center space-y-6 bg-muted/30 rounded-lg border p-8 max-w-md">
            <div className="flex justify-center">
              <AlertCircle className="size-12 text-destructive" />
            </div>
            <div className="space-y-2">
              <h2 className="text-lg font-semibold text-foreground">Failed to load projects</h2>
              <p className="text-sm text-muted-foreground">
                {error?.message || "Something went wrong. Please try again."}
              </p>
            </div>
            <Button onClick={() => refetch()} variant="outline" size="sm">
              Try Again
            </Button>
          </div>
        </div>
      );
    }

    // Loading or no projects - show empty state (TextFlippingBoard)
    const hasProjects = projects && projects.length > 0;
    if (!hasProjects) {
      return <EmptyProjectsState />;
    }

    // Has projects - show project grid
    return (
      <StaggerList className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {projects.map((project) => (
          <StaggerItem key={project.id}>
            <ProjectCard project={project} />
          </StaggerItem>
        ))}
      </StaggerList>
    );
  };

  return (
    <PageWrapper>
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">Projects</h1>
          <p className="text-sm text-zinc-500 dark:text-zinc-400 mt-1">
            Manage and track all your projects in one place.
          </p>
        </div>
        <Button
          onClick={() => setDialogOpen(true)}
          className="bg-amber-600 hover:bg-amber-700 text-white shadow-sm"
        >
          <Plus className="size-4 mr-2" />
          New Project
        </Button>
      </div>

      {/* Content - mutually exclusive states */}
      {renderContent()}

      {/* Create Project Dialog - always rendered */}
      <CreateProjectDialog
        open={dialogOpen}
        onOpenChange={setDialogOpen}
        onProjectCreated={handleProjectCreated}
      />
    </PageWrapper>
  );
};

export default HomePage;
