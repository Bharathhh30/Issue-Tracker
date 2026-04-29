"use client";

import PageWrapper from "@/components/motion/PageWrapper";
import StaggerItem from "@/components/motion/StaggerItem";
import StaggerList from "@/components/motion/StaggerList";
import CreateProjectDialog from "@/components/projects/CreateProjectDialog";
import EmptyProjectsState from "@/components/projects/EmptyProjectsState";
import ProjectCard from "@/components/projects/ProjectCard";
import { useProjects } from "@/hooks/useProjects";

const HomePage = () => {
  const { data: projects, isLoading, isError } = useProjects();

  const hasProjects = !isLoading && !isError && projects && projects.length > 0;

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
        <CreateProjectDialog />
      </div>

      {/* Empty State (loading, error, or no projects) */}
      {!hasProjects && <EmptyProjectsState />}

      {/* Project Grid */}
      {hasProjects && (
        <StaggerList className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {projects.map((project) => (
            <StaggerItem key={project.id}>
              <ProjectCard project={project} />
            </StaggerItem>
          ))}
        </StaggerList>
      )}
    </PageWrapper>
  );
};

export default HomePage;
