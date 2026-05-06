import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useIssuePriorities } from "@/hooks/useIssuePriorities";
import { useIssueStatuses } from "@/hooks/useIssueStatuses";
import { useProjectTags } from "@/hooks/useProjectTags";
import type { IssueFilters } from "@/types/issue";
import type { UserListItem } from "@/types/project";
import { Check, ChevronDown, Search, Tag, X } from "lucide-react";

const ALL = "__all__";
interface IssueFilterBarProps {
  projectId: string;
  filters: Omit<IssueFilters, "search" | "limit" | "offset">;
  search: string;
  onFiltersChange: (f: Omit<IssueFilters, "search" | "limit" | "offset">) => void;
  onSearchChange: (s: string) => void;
  projectMembers?: Array<{ user_id: string; [key: string]: unknown }>;
  userMap?: Map<string, UserListItem>;
}

const IssueFilterBar = ({
  projectId,
  filters,
  search,
  onFiltersChange,
  onSearchChange,
  projectMembers,
  userMap,
}: IssueFilterBarProps) => {
  const { data: statuses } = useIssueStatuses();
  const { data: priorities } = useIssuePriorities();
  const { data: tags } = useProjectTags(projectId);

  const hasActiveFilters =
    filters.status_id ||
    filters.priority_id ||
    filters.assignee_id ||
    (filters.tag_ids && filters.tag_ids.length > 0) ||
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
          {projectMembers?.map((member) => {
            const user = userMap?.get(member.user_id);
            const displayName = user?.display_name || user?.username || member.user_id.slice(0, 8);
            return (
              <SelectItem key={member.user_id} value={member.user_id}>
                {displayName}
              </SelectItem>
            );
          })}
        </SelectContent>
      </Select>

      {/* Tags (multi-select) */}
      {tags && tags.length > 0 && (
        <Popover>
          <PopoverTrigger asChild>
            <Button variant="outline" size="sm" className="h-9 gap-1.5 text-sm">
              <Tag className="size-3.5" />
              {filters.tag_ids && filters.tag_ids.length > 0
                ? `${filters.tag_ids.length} tag${filters.tag_ids.length > 1 ? "s" : ""}`
                : "Tags"}
              <ChevronDown className="size-3 opacity-50" />
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-52 p-2" align="start">
            <div className="space-y-1">
              {tags.map((tag) => (
                <button
                  key={tag.id}
                  type="button"
                  onClick={() => {
                    const currentTagIds = filters.tag_ids || [];
                    const newTagIds = currentTagIds.includes(tag.id)
                      ? currentTagIds.filter((id) => id !== tag.id)
                      : [...currentTagIds, tag.id];
                    onFiltersChange({
                      ...filters,
                      tag_ids: newTagIds.length > 0 ? newTagIds : undefined,
                    });
                  }}
                  className="flex items-center gap-2 w-full px-2 py-1.5 rounded text-sm hover:bg-muted text-left"
                >
                  <span
                    className="size-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: tag.color }}
                  />
                  <span className="flex-1">{tag.name}</span>
                  {filters.tag_ids?.includes(tag.id) && (
                    <Check className="size-3.5 text-amber-500" />
                  )}
                </button>
              ))}
            </div>
            {filters.tag_ids && filters.tag_ids.length > 0 && (
              <div className="border-t mt-2 pt-2">
                <button
                  type="button"
                  onClick={() => onFiltersChange({ ...filters, tag_ids: undefined })}
                  className="text-xs text-muted-foreground hover:text-foreground w-full text-left px-2"
                >
                  Clear tags
                </button>
              </div>
            )}
          </PopoverContent>
        </Popover>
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
