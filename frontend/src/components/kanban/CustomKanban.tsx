import { PageLoader } from "@/components/ui/page-loader";
import { useIssues } from "@/hooks/useIssues";
import { issueService } from "@/services/issue.service";
import type { IssueListItem, IssueStatusLookup } from "@/types/issue";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
import { type DragEvent, useState } from "react";

interface KanbanProps {
  projectId: string;
  onStatusChange: (issueId: string, newStatusId: string) => void;
  readOnly?: boolean;
}

const STATUS_COLORS: Record<string, string> = {
  TODO: "text-zinc-400",
  IN_PROGRESS: "text-blue-400",
  IN_REVIEW: "text-amber-400",
  BLOCKED: "text-red-400",
  DONE: "text-emerald-400",
};

export const CustomKanban = ({ projectId, onStatusChange, readOnly = false }: KanbanProps) => {
  const { data: issuesResponse, isLoading: issuesLoading } = useIssues(projectId);
  const { data: statuses = [], isLoading: statusesLoading } = useQuery({
    queryKey: ["issues", "statuses"],
    queryFn: () => issueService.listStatuses(),
    staleTime: 10 * 60 * 1000,
  });

  // optimistic overrides: issueId -> statusCode
  const [overrides, setOverrides] = useState<Record<string, string>>({});

  if (issuesLoading || statusesLoading) {
    return <PageLoader messages={["Loading kanban board...", "Fetching issues..."]} />;
  }

  const issues = issuesResponse?.data ?? [];
  const sortedStatuses = [...statuses].sort((a, b) => a.sort_order - b.sort_order);

  const getEffectiveCode = (issue: IssueListItem): string =>
    overrides[issue.id] ?? issue.status.code;

  const handleDrop = (issueId: string, targetStatus: IssueStatusLookup) => {
    setOverrides((prev) => ({ ...prev, [issueId]: targetStatus.code }));
    onStatusChange(issueId, targetStatus.id);
  };

  return (
    <div className="flex gap-3 overflow-x-auto pb-4 min-h-[500px]">
      {sortedStatuses.map((status) => {
        const columnIssues = issues
          .filter((i) => getEffectiveCode(i) === status.code)
          .sort((a, b) => a.priority.sort_order - b.priority.sort_order);
        return (
          <Column
            key={status.id}
            status={status}
            issues={columnIssues}
            onDrop={handleDrop}
            readOnly={readOnly}
          />
        );
      })}
    </div>
  );
};

interface ColumnProps {
  status: IssueStatusLookup;
  issues: IssueListItem[];
  onDrop: (issueId: string, targetStatus: IssueStatusLookup) => void;
  readOnly?: boolean;
}

const Column = ({ status, issues, onDrop, readOnly = false }: ColumnProps) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const headingColor = STATUS_COLORS[status.code] ?? "text-muted-foreground";

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    if (readOnly) return;
    e.preventDefault();
    setIsDragOver(true);
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    if (readOnly) return;
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragOver(false);
    }
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    if (readOnly) return;
    e.preventDefault();
    setIsDragOver(false);
    const issueId = e.dataTransfer.getData("issueId");
    if (issueId) {
      onDrop(issueId, status);
    }
  };

  return (
    <div
      className={`flex flex-col w-64 shrink-0 rounded-lg border bg-muted/30 p-3 transition-colors ${
        isDragOver ? "border-primary/50 bg-primary/5" : "border-border"
      }`}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className={`text-xs font-semibold uppercase tracking-wide ${headingColor}`}>
          {status.label}
        </h3>
        <span className="text-xs text-muted-foreground bg-muted rounded-full px-2 py-0.5">
          {issues.length}
        </span>
      </div>
      <div className="flex flex-col gap-2 flex-1">
        <AnimatePresence initial={false}>
          {issues.map((issue) => (
            <Card key={issue.id} issue={issue} readOnly={readOnly} />
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
};

interface CardProps {
  issue: IssueListItem;
  readOnly?: boolean;
}

const Card = ({ issue, readOnly = false }: CardProps) => {
  const handleDragStart = (e: DragEvent<HTMLDivElement>) => {
    if (readOnly) {
      e.preventDefault();
      return;
    }
    e.dataTransfer.setData("issueId", issue.id);
    e.dataTransfer.effectAllowed = "move";
  };

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 4 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      transition={{ duration: 0.15 }}
    >
      <div
        draggable={!readOnly}
        onDragStart={handleDragStart}
        className={`rounded-md border border-border bg-card p-3 shadow-sm hover:shadow-md transition-shadow ${
          readOnly ? "cursor-default" : "cursor-grab active:cursor-grabbing"
        }`}
      >
        <div className="flex items-start gap-2">
          <span
            className="mt-1 size-2 rounded-full shrink-0"
            style={{ backgroundColor: issue.priority.color_hex }}
          />
          <div className="flex-1 min-w-0">
            <span className="font-mono text-xs text-muted-foreground block mb-0.5">
              {issue.issue_key ?? "—"}
            </span>
            <p className="text-sm font-medium text-foreground truncate leading-snug">
              {issue.title}
            </p>
            {issue.assignee_username && (
              <span className="mt-1.5 inline-flex items-center px-1.5 py-0.5 rounded text-xs bg-muted text-muted-foreground">
                {issue.assignee_username}
              </span>
            )}
          </div>
        </div>
      </div>
    </motion.div>
  );
};
