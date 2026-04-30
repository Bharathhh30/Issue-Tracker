"use client";

import { duration, ease } from "@/lib/motion";
import { cn } from "@/lib/utils";
import type { ProjectListItem } from "@/types/project";
import { motion } from "framer-motion";
import { FolderKanban } from "lucide-react";
import { Link } from "react-router-dom";

interface ProjectCardProps {
  project: ProjectListItem;
}

const ProjectCard = ({ project }: ProjectCardProps) => {
  return (
    <Link to={`/projects/${project.id}`}>
      <motion.div
        className={cn(
          "group block rounded-lg border border-border bg-card p-6",
          "shadow-sm hover:shadow-md transition-shadow",
          "dark:shadow-none"
        )}
        whileHover={{
          y: -2,
          transition: { duration: duration.fast, ease: ease.out },
        }}
        whileTap={{ scale: 0.98 }}
      >
        <div className="flex items-center justify-start">
          <div className="flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <FolderKanban className="size-5" />
          </div>
        </div>

        <div className="mt-4 space-y-2">
          <h3 className="text-lg font-semibold text-foreground group-hover:text-primary transition-colors">
            {project.name}
          </h3>
          <p className="text-sm text-muted-foreground line-clamp-2">
            {project.description || "No description"}
          </p>
        </div>
      </motion.div>
    </Link>
  );
};

export default ProjectCard;
