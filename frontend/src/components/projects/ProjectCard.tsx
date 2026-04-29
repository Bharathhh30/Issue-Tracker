"use client";

import { cn } from "@/lib/utils";
import type { ProjectListItem } from "@/types/project";
import { FolderKanban } from "lucide-react";
import { Link } from "react-router-dom";

interface ProjectCardProps {
  project: ProjectListItem;
}

const ProjectCard = ({ project }: ProjectCardProps) => {
  return (
    <Link
      to={`/projects/${project.id}`}
      className={cn(
        "group block rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-6",
        "shadow-[0_1px_4px_rgba(0,0,0,0.06)] hover:shadow-[0_4px_16px_rgba(0,0,0,0.10)]",
        "hover:-translate-y-0.5 transition-all duration-200"
      )}
    >
      <div className="flex items-start justify-between">
        <div className="flex size-10 items-center justify-center rounded-xl bg-amber-50 dark:bg-amber-950/30 text-amber-600 dark:text-amber-400">
          <FolderKanban className="size-5" />
        </div>
        <span className="font-mono text-xs text-zinc-400 dark:text-zinc-500">
          {project.key_prefix}
        </span>
      </div>

      <div className="mt-4 space-y-1">
        <h3 className="text-base font-semibold text-zinc-900 dark:text-zinc-100 group-hover:text-amber-700 dark:group-hover:text-amber-400 transition-colors">
          {project.name}
        </h3>
        {project.description && (
          <p className="text-sm text-zinc-500 dark:text-zinc-400 line-clamp-2">
            {project.description}
          </p>
        )}
      </div>

      <div className="mt-4 pt-4 border-t border-zinc-100 dark:border-zinc-800">
        <span className="text-xs text-zinc-400 dark:text-zinc-500">
          Created{" "}
          {new Date(project.created_at).toLocaleDateString("en-US", {
            month: "short",
            day: "numeric",
            year: "numeric",
          })}
        </span>
      </div>
    </Link>
  );
};

export default ProjectCard;
