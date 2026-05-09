import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useAllUsers } from "@/hooks/useAllUsers";
import { useIssuePriorities } from "@/hooks/useIssuePriorities";
import { useIssueStatuses } from "@/hooks/useIssueStatuses";
import { useProjectMembers } from "@/hooks/useProjectMembers";
import { useProjectTags } from "@/hooks/useProjectTags";
import { cn } from "@/lib/utils";
import type { UserListItem } from "@/types/project";
import { zodResolver } from "@hookform/resolvers/zod";
import MDEditor from "@uiw/react-md-editor";
import { format } from "date-fns";
import { Calendar as CalendarIcon, Check, ChevronDown } from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useMemo, useState } from "react";
import { Controller, useFieldArray, useForm } from "react-hook-form";
import { z } from "zod";

const issueFormSchema = z.object({
  title: z.string().min(1, "Title is required").max(255),
  description: z.string().max(10000).optional(),
  status_id: z.string().min(1, "Status is required"),
  priority_id: z.string().min(1, "Priority is required"),
  assignee_id: z.string().optional(),
  existing_tag_ids: z.array(z.string()).optional().default([]),
  new_tags: z
    .array(z.object({ name: z.string(), color: z.string() }))
    .optional()
    .default([]),
  story_points: z
    .number()
    .int()
    .optional()
    .refine((v) => v === undefined || [1, 2, 3, 5, 8, 13].includes(v), {
      message: "Must be 1, 2, 3, 5, 8, or 13",
    }),
  due_date: z.date().optional(),
});

const TAG_COLORS = [
  "#EF4444",
  "#F97316",
  "#F59E0B",
  "#84CC16",
  "#22C55E",
  "#3B82F6",
  "#8B5CF6",
  "#EC4899",
];

export type IssueFormData = z.infer<typeof issueFormSchema>;

export interface IssueFormProps {
  mode: "create" | "edit";
  projectId: string;
  defaultValues?: Partial<IssueFormData>;
  onSubmit: (data: IssueFormData) => void;
  isPending: boolean;
  onCancel: () => void;
  submitLabel?: string;
}

const IssueForm = ({
  mode,
  projectId,
  defaultValues,
  onSubmit,
  isPending,
  onCancel,
  submitLabel = "Submit",
}: IssueFormProps) => {
  const { resolvedTheme } = useTheme();

  // State for search inputs and new tag creation
  const [tagSearch, setTagSearch] = useState("");
  const [assigneeSearch, setAssigneeSearch] = useState("");
  const [newTagName, setNewTagName] = useState("");
  const [newTagColor, setNewTagColor] = useState("#3B82F6");

  const { data: statuses = [], isLoading: statusesLoading } = useIssueStatuses();
  const { data: priorities = [], isLoading: prioritiesLoading } = useIssuePriorities();
  const { data: members = [] } = useProjectMembers(projectId);
  const { data: tags = [] } = useProjectTags(projectId);
  const { data: allUsers } = useAllUsers();

  const form = useForm<IssueFormData>({
    resolver: zodResolver(issueFormSchema),
    defaultValues: {
      title: defaultValues?.title ?? "",
      description: defaultValues?.description ?? "",
      status_id: defaultValues?.status_id ?? "",
      priority_id: defaultValues?.priority_id ?? "",
      assignee_id: defaultValues?.assignee_id ?? undefined,
      existing_tag_ids: defaultValues?.existing_tag_ids ?? [],
      new_tags: defaultValues?.new_tags ?? [],
      story_points: defaultValues?.story_points ?? undefined,
      due_date: defaultValues?.due_date ?? undefined,
    },
  });

  const {
    register,
    handleSubmit,
    control,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = form;

  useEffect(() => {
    if (statuses.length === 0 || priorities.length === 0) return;
    if (!defaultValues?.status_id && !defaultValues?.priority_id) return;

    if (defaultValues?.status_id) {
      form.setValue("status_id", defaultValues.status_id, { shouldDirty: false });
    }
    if (defaultValues?.priority_id) {
      form.setValue("priority_id", defaultValues.priority_id, { shouldDirty: false });
    }
  }, [
    statuses.length,
    priorities.length,
    defaultValues?.status_id,
    defaultValues?.priority_id,
    form.setValue,
  ]);

  const {
    fields: newTagsFields,
    append: appendNewTag,
    remove: removeNewTag,
  } = useFieldArray({
    control,
    name: "new_tags",
  });

  // Watch form values for single-select and multi-select
  const selectedAssigneeId = watch("assignee_id");
  const selectedExistingTagIds = watch("existing_tag_ids") || [];

  // Create user lookup map
  const userMap = useMemo(() => {
    const map = new Map<string, UserListItem>();
    if (allUsers) {
      for (const u of allUsers) {
        map.set(u.id, u);
      }
    }
    return map;
  }, [allUsers]);

  // Filter members and tags based on search
  const filteredMembers = members.filter((member) => {
    const user = userMap.get(member.user_id);
    const displayName = user?.display_name || user?.username || member.user_id;
    return displayName.toLowerCase().includes(assigneeSearch.toLowerCase());
  });

  const filteredTags = tags.filter((tag) =>
    tag.name.toLowerCase().includes(tagSearch.toLowerCase())
  );

  // Selection functions for single-select assignee
  const selectAssignee = (userId: string) => {
    const newValue = selectedAssigneeId === userId ? undefined : userId;
    setValue("assignee_id", newValue);
  };

  const toggleExistingTag = (id: string) => {
    const current = selectedExistingTagIds;
    const updated = current.includes(id) ? current.filter((t) => t !== id) : [...current, id];
    setValue("existing_tag_ids", updated);
  };

  const handleFormSubmit = async (data: IssueFormData) => {
    await onSubmit(data);
    if (mode === "create") {
      reset();
      setTagSearch("");
      setAssigneeSearch("");
      setNewTagName("");
      setNewTagColor("#3B82F6");
    }
  };

  const totalTagCount = selectedExistingTagIds.length + newTagsFields.length;

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)}>
      <div className="space-y-5">
        {/* Title Field */}
        <div className="space-y-2">
          <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
            Title <span className="text-red-500 ml-0.5">*</span>
          </Label>
          <Input
            {...register("title")}
            className="h-10 bg-zinc-50 border-zinc-200 focus-visible:ring-amber-500 focus-visible:border-amber-500 transition-all duration-150 dark:bg-zinc-800 dark:border-zinc-700 dark:focus-visible:ring-amber-500 dark:focus-visible:border-amber-500"
            placeholder="Enter issue title..."
          />
          {errors.title && <p className="text-xs text-red-500">{errors.title.message}</p>}
        </div>

        {/* Description Field */}
        <div className="space-y-2">
          <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
            Description
          </Label>
          <Controller
            control={control}
            name="description"
            render={({ field }) => (
              <div data-color-mode={resolvedTheme === "dark" ? "dark" : "light"}>
                <MDEditor
                  value={field.value ?? ""}
                  onChange={(val) => field.onChange(val ?? "")}
                  preview="live"
                  height={180}
                  data-color-mode={resolvedTheme === "dark" ? "dark" : "light"}
                />
              </div>
            )}
          />
          {errors.description && (
            <p className="text-xs text-red-500">{errors.description.message}</p>
          )}
        </div>

        {/* Two-column row: Status and Priority */}
        <div className="grid grid-cols-2 gap-4">
          {/* Status Field */}
          <div className="space-y-2">
            <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
              Status <span className="text-red-500 ml-0.5">*</span>
            </Label>
            <Controller
              name="status_id"
              control={control}
              render={({ field }) => (
                <Select value={field.value ?? ""} onValueChange={field.onChange}>
                  <SelectTrigger>
                    <SelectValue placeholder={statusesLoading ? "Loading..." : "Select status"} />
                  </SelectTrigger>
                  <SelectContent>
                    {statuses.map((s) => (
                      <SelectItem key={s.id} value={s.id}>
                        {s.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            />
            {errors.status_id && (
              <p className="text-xs text-destructive">{errors.status_id.message}</p>
            )}
          </div>

          {/* Priority Field */}
          <div className="space-y-2">
            <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
              Priority <span className="text-red-500 ml-0.5">*</span>
            </Label>
            <Controller
              name="priority_id"
              control={control}
              render={({ field }) => (
                <Select value={field.value ?? ""} onValueChange={field.onChange}>
                  <SelectTrigger>
                    <SelectValue
                      placeholder={prioritiesLoading ? "Loading..." : "Select priority"}
                    />
                  </SelectTrigger>
                  <SelectContent>
                    {priorities.map((p) => (
                      <SelectItem key={p.id} value={p.id}>
                        <div className="flex items-center gap-2">
                          <span
                            className="size-2 rounded-full inline-block shrink-0"
                            style={{ backgroundColor: p.color_hex }}
                          />
                          {p.label}
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              )}
            />
            {errors.priority_id && (
              <p className="text-xs text-destructive">{errors.priority_id.message}</p>
            )}
          </div>
        </div>

        {/* Assignee field */}
        <div className="space-y-1.5">
          <Label className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            ASSIGNEE
          </Label>
          <Popover>
            <PopoverTrigger asChild>
              <Button variant="outline" className="w-full justify-between font-normal">
                {selectedAssigneeId
                  ? (() => {
                      const user = userMap.get(selectedAssigneeId);
                      return (
                        user?.display_name || user?.username || `${selectedAssigneeId.slice(0, 8)}…`
                      );
                    })()
                  : "Select assignee"}
                <ChevronDown className="h-4 w-4 opacity-50" />
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-full p-0" align="start">
              <div className="p-2 border-b">
                <Input
                  placeholder="Search members..."
                  value={assigneeSearch}
                  onChange={(e) => setAssigneeSearch(e.target.value)}
                  className="h-8"
                />
              </div>
              <div className="max-h-48 overflow-y-auto p-1">
                {filteredMembers.map((member) => {
                  const isSelected = selectedAssigneeId === member.user_id;
                  const user = userMap.get(member.user_id);
                  const displayName =
                    user?.display_name || user?.username || `${member.user_id.slice(0, 8)}…`;
                  const initial = displayName.charAt(0).toUpperCase();
                  return (
                    <button
                      key={member.id}
                      type="button"
                      onClick={() => {
                        selectAssignee(member.user_id);
                        setAssigneeSearch("");
                      }}
                      className="flex items-center justify-between gap-2 px-2 py-1.5 rounded cursor-pointer hover:bg-muted w-full text-left"
                    >
                      <div className="flex items-center gap-2">
                        <div className="w-6 h-6 rounded-full bg-amber-500 flex items-center justify-center text-white text-xs font-bold shrink-0">
                          {initial}
                        </div>
                        <span className="text-sm">{displayName}</span>
                      </div>
                      {isSelected && <Check className="h-4 w-4 text-amber-500" />}
                    </button>
                  );
                })}
              </div>
            </PopoverContent>
          </Popover>
        </div>

        {/* Tags field */}
        <div className="space-y-1.5">
          <Label className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            TAGS
          </Label>
          <Popover>
            <PopoverTrigger asChild>
              <Button variant="outline" className="w-full justify-between font-normal">
                {totalTagCount > 0 ? `${totalTagCount} tag(s)` : "Select or create tags"}
                <ChevronDown className="h-4 w-4 opacity-50" />
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-80 p-0" align="start">
              {/* Search */}
              <div className="p-2 border-b">
                <Input
                  placeholder="Search tags..."
                  value={tagSearch}
                  onChange={(e) => setTagSearch(e.target.value)}
                  className="h-8"
                />
              </div>
              {/* Existing tags list */}
              <div className="max-h-40 overflow-y-auto p-1">
                {filteredTags.map((tag) => {
                  const isSelected = selectedExistingTagIds.includes(tag.id);
                  return (
                    <button
                      key={tag.id}
                      type="button"
                      onClick={() => toggleExistingTag(tag.id)}
                      className="flex items-center gap-2 px-2 py-1.5 rounded cursor-pointer hover:bg-muted w-full text-left"
                    >
                      <div
                        className={cn(
                          "w-4 h-4 border rounded flex items-center justify-center",
                          isSelected && "bg-amber-500 border-amber-500"
                        )}
                      >
                        {isSelected && <Check className="h-3 w-3 text-white" />}
                      </div>
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: tag.color }}
                      />
                      <span className="text-sm">{tag.name}</span>
                    </button>
                  );
                })}
              </div>
              {/* Create new tag */}
              <div className="p-2 border-t space-y-2">
                <p className="text-xs font-semibold text-muted-foreground">Create new tag</p>
                <Input
                  placeholder="Tag name..."
                  value={newTagName}
                  onChange={(e) => setNewTagName(e.target.value)}
                  className="h-8"
                />
                <div className="flex gap-1 flex-wrap">
                  {TAG_COLORS.map((color) => (
                    <button
                      key={color}
                      type="button"
                      onClick={() => setNewTagColor(color)}
                      className={cn(
                        "w-5 h-5 rounded-full border-2",
                        newTagColor === color ? "border-foreground" : "border-transparent"
                      )}
                      style={{ backgroundColor: color }}
                    />
                  ))}
                </div>
                <Button
                  type="button"
                  size="sm"
                  className="w-full"
                  disabled={!newTagName.trim()}
                  onClick={() => {
                    if (newTagName.trim()) {
                      appendNewTag({
                        name: newTagName.trim(),
                        color: newTagColor,
                      });
                      setNewTagName("");
                    }
                  }}
                >
                  Add tag
                </Button>
              </div>
            </PopoverContent>
          </Popover>
          {/* Show selected tag badges */}
          {(selectedExistingTagIds.length > 0 || newTagsFields.length > 0) && (
            <div className="flex flex-wrap gap-1 mt-1">
              {/* existing */}
              {selectedExistingTagIds.map((id) => {
                const t = tags.find((t) => t.id === id);
                return t ? (
                  <span
                    key={id}
                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs border"
                    style={{ borderColor: t.color, color: t.color }}
                  >
                    <span
                      className="w-1.5 h-1.5 rounded-full"
                      style={{ backgroundColor: t.color }}
                    />
                    {t.name}
                    <button type="button" onClick={() => toggleExistingTag(id)}>
                      ×
                    </button>
                  </span>
                ) : null;
              })}
              {/* new tags */}
              {newTagsFields.map((tag, i) => (
                <span
                  key={tag.id}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs border"
                  style={{ borderColor: tag.color, color: tag.color }}
                >
                  <span
                    className="w-1.5 h-1.5 rounded-full"
                    style={{ backgroundColor: tag.color }}
                  />
                  {tag.name} <span className="text-muted-foreground">(new)</span>
                  <button type="button" onClick={() => removeNewTag(i)}>
                    ×
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Two-column row: Story Points and Due Date */}
        <div className="grid grid-cols-2 gap-4">
          {/* Story Points */}
          <div className="space-y-2">
            <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
              Story Points
            </Label>
            <Select
              onValueChange={(value) =>
                setValue("story_points", value === "none" ? undefined : Number.parseInt(value))
              }
              value={watch("story_points")?.toString() ?? "none"}
            >
              <SelectTrigger className="w-full h-10 bg-zinc-50 border-zinc-200 focus:ring-amber-500 focus:border-amber-500 dark:bg-zinc-800 dark:border-zinc-700">
                <SelectValue placeholder="Select story points..." />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">None</SelectItem>
                <SelectItem value="1">1</SelectItem>
                <SelectItem value="2">2</SelectItem>
                <SelectItem value="3">3</SelectItem>
                <SelectItem value="5">5</SelectItem>
                <SelectItem value="8">8</SelectItem>
                <SelectItem value="13">13</SelectItem>
              </SelectContent>
            </Select>
            {errors.story_points && (
              <p className="text-xs text-red-500">{errors.story_points.message}</p>
            )}
          </div>

          {/* Due Date */}
          <div className="space-y-2">
            <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
              Due Date
            </Label>
            <Controller
              control={control}
              name="due_date"
              render={({ field }) => (
                <Popover>
                  <PopoverTrigger asChild>
                    <Button
                      variant="outline"
                      className={cn(
                        "w-full justify-start text-left font-normal h-10 bg-zinc-50 border-zinc-200 focus-visible:ring-amber-500 focus-visible:border-amber-500 transition-all duration-150 dark:bg-zinc-800 dark:border-zinc-700 dark:focus-visible:ring-amber-500 dark:focus-visible:border-amber-500",
                        !field.value && "text-muted-foreground"
                      )}
                      type="button"
                    >
                      <CalendarIcon className="mr-2 size-4" />
                      {field.value ? format(field.value, "PPP") : "Pick a date"}
                    </Button>
                  </PopoverTrigger>
                  <PopoverContent className="w-auto p-3" align="start">
                    <Calendar
                      mode="single"
                      selected={field.value}
                      onSelect={field.onChange}
                      disabled={(date) => date < new Date(new Date().setHours(0, 0, 0, 0))}
                      initialFocus
                    />
                  </PopoverContent>
                </Popover>
              )}
            />
          </div>
        </div>

        {/* Submit and Cancel buttons */}
        <div className="flex justify-end gap-2 pt-4">
          <Button type="button" variant="outline" onClick={onCancel} disabled={isPending}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending ? "Saving..." : submitLabel}
          </Button>
        </div>
      </div>
    </form>
  );
};

export default IssueForm;
export { issueFormSchema };
