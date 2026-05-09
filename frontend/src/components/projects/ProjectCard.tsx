"use client";

import { duration, ease } from "@/lib/motion";
import { cn } from "@/lib/utils";
import type { ProjectListItem, ProjectSummary } from "@/types/project";
import { motion } from "framer-motion";
import { FolderKanban } from "lucide-react";
import { Link } from "react-router-dom";

interface ProjectCardProps {
  project: ProjectListItem | ProjectSummary;
  role?: "pm" | "member";
}

const ProjectCard = ({ project, role }: ProjectCardProps) => {
  return (
    <Link to={`/projects/${project.id}`} className="h-full">
      <motion.div
        className={cn(
          "group h-full flex flex-col rounded-lg border border-border bg-card p-6 relative",
          "shadow-sm hover:shadow-md transition-shadow",
          "dark:shadow-none"
        )}
        whileHover={{
          y: -2,
          transition: { duration: duration.fast, ease: ease.out },
        }}
        whileTap={{ scale: 0.98 }}
      >
        <div className="flex items-center justify-between">
          <div className="flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <FolderKanban className="size-5" />
          </div>

          {/* Role Badge */}
          {role && (
            <div className="absolute top-4 right-4">
              {role === "pm" ? (
                <span className="text-xs px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-600 font-medium">
                  PM
                </span>
              ) : (
                <span className="text-xs px-1.5 py-0.5 rounded bg-muted text-muted-foreground font-medium">
                  Member
                </span>
              )}
            </div>
          )}
        </div>

        <div className="mt-4 flex-1 flex flex-col">
          <h3 className="text-lg font-semibold text-foreground group-hover:text-primary transition-colors truncate">
            {project.name}
          </h3>
          <p className="text-sm text-muted-foreground line-clamp-2 min-h-[2.5rem] mt-2">
            {project.description || "No description"}
          </p>
        </div>
      </motion.div>
    </Link>
  );
};

export default ProjectCard;
