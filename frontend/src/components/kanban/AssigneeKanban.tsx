import { PageLoader } from "@/components/ui/page-loader";
import { useIssues } from "@/hooks/useIssues";
import type { IssueListItem } from "@/types/issue";
import type { ProjectMember, UserListItem } from "@/types/project";
import { AnimatePresence, motion } from "motion/react";
import { type DragEvent, useState } from "react";

interface AssigneeKanbanProps {
  projectId: string;
  members: ProjectMember[];
  userMap: Map<string, UserListItem>;
  onAssigneeChange: (issueId: string, newAssigneeId: string | null) => void;
  readOnly?: boolean;
}

export const AssigneeKanban = ({
  projectId,
  members,
  userMap,
  onAssigneeChange,
  readOnly = false,
}: AssigneeKanbanProps) => {
  const { data: issuesResponse, isLoading } = useIssues(projectId);
  // optimistic overrides: issueId -> assigneeId (null = unassigned)
  const [overrides, setOverrides] = useState<Record<string, string | null>>({});

  if (isLoading) {
    return <PageLoader messages={["Loading assignments..."]} />;
  }

  const issues = issuesResponse?.data ?? [];

  const getEffectiveAssigneeId = (issue: IssueListItem): string | null => {
    if (issue.id in overrides) return overrides[issue.id];
    return issue.assignee_id;
  };

  const handleDrop = (issueId: string, newAssigneeId: string | null) => {
    setOverrides((prev) => ({ ...prev, [issueId]: newAssigneeId }));
    onAssigneeChange(issueId, newAssigneeId);
  };

  // Build columns: one per member + one "Unassigned" column first
  const unassignedIssues = issues
    .filter((i) => getEffectiveAssigneeId(i) === null)
    .sort((a, b) => a.priority.sort_order - b.priority.sort_order);

  return (
    <div className="flex gap-3 overflow-x-auto pb-4 min-h-[400px]">
      {/* Unassigned column */}
      <AssigneeColumn
        columnId={null}
        label="Unassigned"
        initial="?"
        color="bg-zinc-400"
        issues={unassignedIssues}
        onDrop={handleDrop}
        readOnly={readOnly}
      />
      {/* One column per member */}
      {members.map((member) => {
        const user = userMap.get(member.user_id);
        const displayName = user?.display_name ?? user?.username ?? member.user_id.slice(0, 8);
        const initial = displayName.charAt(0).toUpperCase();
        const memberIssues = issues
          .filter((i) => getEffectiveAssigneeId(i) === member.user_id)
          .sort((a, b) => a.priority.sort_order - b.priority.sort_order);
        return (
          <AssigneeColumn
            key={member.user_id}
            columnId={member.user_id}
            label={displayName}
            initial={initial}
            color="bg-amber-500"
            issues={memberIssues}
            onDrop={handleDrop}
            readOnly={readOnly}
          />
        );
      })}
    </div>
  );
};

interface AssigneeColumnProps {
  columnId: string | null;
  label: string;
  initial: string;
  color: string;
  issues: IssueListItem[];
  onDrop: (issueId: string, newAssigneeId: string | null) => void;
  readOnly?: boolean;
}

const AssigneeColumn = ({
  columnId,
  label,
  initial,
  color,
  issues,
  onDrop,
  readOnly = false,
}: AssigneeColumnProps) => {
  const [isDragOver, setIsDragOver] = useState(false);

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
      onDrop(issueId, columnId);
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
      <div className="flex items-center gap-2 mb-3">
        <div
          className={`w-6 h-6 rounded-full ${color} flex items-center justify-center text-white font-bold text-xs shrink-0`}
        >
          {initial}
        </div>
        <h3 className="text-xs font-semibold text-foreground truncate flex-1">{label}</h3>
        <span className="text-xs text-muted-foreground bg-muted rounded-full px-2 py-0.5 shrink-0">
          {issues.length}
        </span>
      </div>
      <div className="flex flex-col gap-2 flex-1">
        <AnimatePresence initial={false}>
          {issues.map((issue) => (
            <AssigneeCard key={issue.id} issue={issue} readOnly={readOnly} />
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
};

const AssigneeCard = ({
  issue,
  readOnly = false,
}: { issue: IssueListItem; readOnly?: boolean }) => {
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
            <span className="mt-1 inline-flex items-center px-1.5 py-0.5 rounded text-xs bg-muted text-muted-foreground">
              {issue.status.label}
            </span>
          </div>
        </div>
      </div>
    </motion.div>
  );
};
