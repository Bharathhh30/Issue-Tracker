"use client";

import PageWrapper from "@/components/motion/PageWrapper";
import StaggerItem from "@/components/motion/StaggerItem";
import StaggerList from "@/components/motion/StaggerList";
import CreateProjectDialog from "@/components/projects/CreateProjectDialog";
import EmptyProjectsState from "@/components/projects/EmptyProjectsState";
import ProjectCard from "@/components/projects/ProjectCard";
import { Button } from "@/components/ui/button";
import { PageLoader } from "@/components/ui/page-loader";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useMyProjects } from "@/hooks/useMyProjects";
import type { Project, ProjectSummary } from "@/types/project";
import { AlertCircle, Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

const HomePage = () => {
  const { data: userProjects, isLoading, isError, error, refetch } = useMyProjects();
  const navigate = useNavigate();
  const [dialogOpen, setDialogOpen] = useState(false);

  const handleProjectCreated = (project: Project) => {
    toast.success("Project created successfully");
    navigate(`/projects/${project.id}`);
  };

  const pmProjects = userProjects?.pm_projects || [];
  const memberProjects = userProjects?.member_projects || [];
  const hasAnyProjects = pmProjects.length > 0 || memberProjects.length > 0;

  // Determine default active tab - prefer "My Projects" if both have projects
  const defaultTab = pmProjects.length > 0 ? "pm" : "member";

  const renderProjectGrid = (projects: ProjectSummary[], role: "pm" | "member") => {
    if (projects.length === 0) {
      return (
        <div className="flex items-center justify-center py-12">
          <p className="text-sm text-muted-foreground">No projects here yet</p>
        </div>
      );
    }

    return (
      <StaggerList className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 auto-rows-fr">
        {projects.map((project) => (
          <StaggerItem key={project.id} className="h-full">
            <ProjectCard project={project} role={role} />
          </StaggerItem>
        ))}
      </StaggerList>
    );
  };

  const renderContent = () => {
    // Loading state
    if (isLoading) {
      return <PageLoader />;
    }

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

    // No projects at all - show empty state
    if (!hasAnyProjects) {
      return <EmptyProjectsState />;
    }

    // Has projects - show tabs
    return (
      <Tabs defaultValue={defaultTab} className="space-y-6">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="pm" className="relative">
            My Projects ({pmProjects.length})
          </TabsTrigger>
          <TabsTrigger value="member" className="relative">
            Member Of ({memberProjects.length})
          </TabsTrigger>
        </TabsList>

        <TabsContent value="pm">{renderProjectGrid(pmProjects, "pm")}</TabsContent>

        <TabsContent value="member">{renderProjectGrid(memberProjects, "member")}</TabsContent>
      </Tabs>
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
