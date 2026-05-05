import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useIssuePriorities } from "@/hooks/useIssuePriorities";
import { useIssueStatuses } from "@/hooks/useIssueStatuses";
import { useProjectMembers } from "@/hooks/useProjectMembers";
import { useProjectTags } from "@/hooks/useProjectTags";
import type { IssueFilters } from "@/types/issue";
import { Search, X } from "lucide-react";

const ALL = "__all__";
interface IssueFilterBarProps {
  projectId: string;
  filters: Omit<IssueFilters, "search" | "limit" | "offset">;
  search: string;
  onFiltersChange: (f: Omit<IssueFilters, "search" | "limit" | "offset">) => void;
  onSearchChange: (s: string) => void;
}

const IssueFilterBar = ({
  projectId,
  filters,
  search,
  onFiltersChange,
  onSearchChange,
}: IssueFilterBarProps) => {
  const { data: statuses } = useIssueStatuses();
  const { data: priorities } = useIssuePriorities();
  const { data: members } = useProjectMembers(projectId);
  const { data: tags } = useProjectTags(projectId);

  const hasActiveFilters =
    filters.status_id ||
    filters.priority_id ||
    filters.assignee_id ||
    filters.tag_ids?.length ||
    search;

  const clearAll = () => {
    onFiltersChange({});
    onSearchChange("");
  };

  return (
    <div className="flex flex-wrap items-center gap-3">
      {/* Search */}
      <div className="relative flex-1 min-w-[200px] max-w-sm">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
        <Input
          placeholder="Search issues..."
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          className="pl-9"
        />
      </div>

      {/* Status */}
      <Select
        value={filters.status_id ?? ALL}
        onValueChange={(v) => onFiltersChange({ ...filters, status_id: v === ALL ? undefined : v })}
      >
        <SelectTrigger className="w-[150px]">
          <SelectValue placeholder="Status" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={ALL}>All statuses</SelectItem>
          {statuses?.map((s) => (
            <SelectItem key={s.id} value={s.id}>
              {s.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {/* Priority */}
      <Select
        value={filters.priority_id ?? ALL}
        onValueChange={(v) =>
          onFiltersChange({ ...filters, priority_id: v === ALL ? undefined : v })
        }
      >
        <SelectTrigger className="w-[150px]">
          <SelectValue placeholder="Priority" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={ALL}>All priorities</SelectItem>
          {priorities?.map((p) => (
            <SelectItem key={p.id} value={p.id}>
              {p.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {/* Assignee */}
      <Select
        value={filters.assignee_id ?? ALL}
        onValueChange={(v) =>
          onFiltersChange({ ...filters, assignee_id: v === ALL ? undefined : v })
        }
      >
        <SelectTrigger className="w-[150px]">
          <SelectValue placeholder="Assignee" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={ALL}>All assignees</SelectItem>
          {members?.map((m) => (
            <SelectItem key={m.id} value={m.id}>
              {m.display_name ?? m.username}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {/* Tags (multi-select) */}
      {tags && tags.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          {tags.map((tag) => {
            const isActive = filters.tag_ids?.includes(tag.id);
            return (
              <button
                key={tag.id}
                type="button"
                onClick={() => {
                  const current = filters.tag_ids ?? [];
                  const next = isActive
                    ? current.filter((id) => id !== tag.id)
                    : [...current, tag.id];
                  onFiltersChange({ ...filters, tag_ids: next.length ? next : undefined });
                }}
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs border transition-colors ${
                  isActive
                    ? "bg-primary text-primary-foreground border-primary"
                    : "bg-muted/50 text-muted-foreground border-border hover:bg-muted"
                }`}
              >
                <span className="size-2 rounded-full" style={{ backgroundColor: tag.color }} />
                {tag.name}
              </button>
            );
          })}
        </div>
      )}
      {/* Clear */}
      {hasActiveFilters && (
        <Button variant="ghost" size="sm" onClick={clearAll} className="text-muted-foreground">
          <X className="size-4 mr-1" />
          Clear
        </Button>
      )}
    </div>
  );
};

export default IssueFilterBar;
