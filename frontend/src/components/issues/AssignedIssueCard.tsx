"use client";

import { cn } from "@/lib/utils";
import type { IssueListItem } from "@/types/issue";
import type { ProjectSummary } from "@/types/project";
import { format, parseISO } from "date-fns";
import { Folder } from "lucide-react";
import { Link } from "react-router-dom";

interface AssignedIssueCardProps {
  issue: IssueListItem & { project: ProjectSummary };
}

const AssignedIssueCard = ({ issue }: AssignedIssueCardProps) => {
  const formatDate = (dateString: string) => {
    try {
      return format(parseISO(dateString), "MMM d, yyyy");
    } catch {
      return dateString;
    }
  };

  return (
    <Link to={`/projects/${issue.project.id}/issues/${issue.id}`}>
      <div className="flex flex-col gap-2 p-4 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 hover:border-amber-300 dark:hover:border-amber-700 hover:shadow-sm transition-all cursor-pointer">
        {/* Top row: issue key + project badge */}
        <div className="flex items-center justify-between">
          <span className="font-mono text-xs text-zinc-500 dark:text-zinc-400">
            {issue.issue_key ?? "—"}
          </span>
          <div className="flex items-center gap-1.5 px-2 py-1 bg-zinc-100 dark:bg-zinc-800 rounded-md">
            <Folder className="size-3 text-zinc-600 dark:text-zinc-400" />
            <span className="text-xs font-medium text-zinc-600 dark:text-zinc-400 truncate max-w-[120px]">
              {issue.project.name}
            </span>
          </div>
        </div>

        {/* Title */}
        <h3 className="text-sm font-medium text-zinc-900 dark:text-zinc-100 line-clamp-1">
          {issue.title}
        </h3>

        {/* Bottom row: status badge + priority dot + date */}
        <div className="flex items-center justify-between text-xs">
          <div className="flex items-center gap-2">
            <span
              className={cn(
                "px-2 py-1 rounded-md font-medium",
                "bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400"
              )}
            >
              {issue.status.label}
            </span>
            <div className="flex items-center gap-1.5">
              <span
                className="size-2 rounded-full shrink-0"
                style={{ backgroundColor: issue.priority.color_hex }}
              />
              <span className="text-zinc-500 dark:text-zinc-400">{issue.priority.label}</span>
            </div>
          </div>
          <span className="text-zinc-500 dark:text-zinc-400 shrink-0">
            {formatDate(issue.created_at)}
          </span>
        </div>
      </div>
    </Link>
  );
};

export default AssignedIssueCard;
