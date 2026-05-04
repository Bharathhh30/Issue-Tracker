import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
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
import { useCreateIssue } from "@/hooks/useCreateIssue";
import { useCurrentUser } from "@/hooks/useCurrentUser";
import { useIssuePriorities } from "@/hooks/useIssuePriorities";
import { useIssueStatuses } from "@/hooks/useIssueStatuses";
import { useProjectMembers } from "@/hooks/useProjectMembers";
import { useProjectTags } from "@/hooks/useProjectTags";
import { cn } from "@/lib/utils";
import type { CreateIssuePayload, Issue } from "@/types/issue";
import { zodResolver } from "@hookform/resolvers/zod";
import MDEditor from "@uiw/react-md-editor";
import { format } from "date-fns";
import { Calendar as CalendarIcon, Check, ChevronDown } from "lucide-react";
import { useTheme } from "next-themes";
import { useState } from "react";
import { Controller, useFieldArray, useForm } from "react-hook-form";
import { z } from "zod";

const schema = z.object({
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

type FormData = z.infer<typeof schema>;

interface CreateIssueDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  onIssueCreated?: (issue: Issue) => void;
}

const CreateIssueDialog = ({
  open,
  onOpenChange,
  projectId,
  onIssueCreated,
}: CreateIssueDialogProps) => {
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
  const { data: currentUser } = useCurrentUser();

  const {
    register,
    handleSubmit,
    control,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      due_date: undefined,
      assignee_id: undefined,
      existing_tag_ids: [],
      new_tags: [],
    },
  });

  const {
    fields: newTagsFields,
    append: appendNewTag,
    remove: removeNewTag,
  } = useFieldArray({
    control,
    name: "new_tags",
  });

  const createIssue = useCreateIssue({
    onSuccess: (issue) => {
      onIssueCreated?.(issue);
      onOpenChange(false);
      reset();
      setTagSearch("");
      setAssigneeSearch("");
      setNewTagName("");
      setNewTagColor("#3B82F6");
    },
  });

  // Watch form values for single-select and multi-select
  const selectedAssigneeId = watch("assignee_id");
  const selectedExistingTagIds = watch("existing_tag_ids") || [];

  // Filter members and tags based on search
  const filteredMembers = members.filter((member) =>
    (member.display_name || member.username).toLowerCase().includes(assigneeSearch.toLowerCase())
  );

  const filteredTags = tags.filter((tag) =>
    tag.name.toLowerCase().includes(tagSearch.toLowerCase())
  );

  // Selection functions for single-select assignee
  const selectAssignee = (id: string) => {
    const newValue = selectedAssigneeId === id ? undefined : id;
    setValue("assignee_id", newValue);
  };

  const toggleExistingTag = (id: string) => {
    const current = selectedExistingTagIds;
    const updated = current.includes(id) ? current.filter((t) => t !== id) : [...current, id];
    setValue("existing_tag_ids", updated);
  };

  const onSubmit = async (data: FormData) => {
    const payload: CreateIssuePayload = {
      project_id: projectId,
      title: data.title,
      description: data.description || null,
      status_id: data.status_id,
      priority_id: data.priority_id,
      reporter_id: currentUser?.id ?? "",
      assignee_id: data.assignee_id ?? null,
      due_date: data.due_date ? format(data.due_date, "yyyy-MM-dd") : null,
      story_points: data.story_points ?? null,
      existing_tag_ids: data.existing_tag_ids ?? [],
      new_tags: data.new_tags ?? [],
    };

    createIssue.mutate(payload);
  };

  const isPending = createIssue.isPending;
  const totalTagCount = selectedExistingTagIds.length + newTagsFields.length;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="flex flex-col gap-0 p-0 sm:max-w-2xl max-h-[90vh] overflow-hidden">
        {/* Fixed header */}
        <div className="px-6 pt-6 pb-4 border-b border-border shrink-0">
          <DialogTitle className="text-lg font-semibold">Create Issue</DialogTitle>
        </div>

        {/* Scrollable middle - the form without submit button */}
        <div className="overflow-y-auto flex-1 px-6 py-4">
          <form id="create-issue-form" onSubmit={handleSubmit(onSubmit)}>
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
                  <Select
                    onValueChange={(v) => setValue("status_id", v)}
                    value={watch("status_id")}
                  >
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
                  {errors.status_id && (
                    <p className="text-xs text-destructive">{errors.status_id.message}</p>
                  )}
                </div>

                {/* Priority Field */}
                <div className="space-y-2">
                  <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                    Priority <span className="text-red-500 ml-0.5">*</span>
                  </Label>
                  <Select
                    onValueChange={(v) => setValue("priority_id", v)}
                    value={watch("priority_id")}
                  >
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
                            const assignee = members.find((m) => m.id === selectedAssigneeId);
                            return assignee
                              ? assignee.display_name || assignee.username
                              : "Select assignee";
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
                        const isSelected = selectedAssigneeId === member.id;
                        return (
                          <button
                            key={member.id}
                            type="button"
                            onClick={() => {
                              selectAssignee(member.id);
                              setAssigneeSearch("");
                            }}
                            className="flex items-center justify-between gap-2 px-2 py-1.5 rounded cursor-pointer hover:bg-muted w-full text-left"
                          >
                            <div className="flex items-center gap-2">
                              <div className="w-6 h-6 rounded-full bg-amber-500 flex items-center justify-center text-white text-xs font-bold shrink-0">
                                {(member.display_name || member.username).charAt(0).toUpperCase()}
                              </div>
                              <span className="text-sm">
                                {member.display_name || member.username}
                              </span>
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
                      setValue(
                        "story_points",
                        value === "none" ? undefined : Number.parseInt(value)
                      )
                    }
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
                            initialFocus
                          />
                        </PopoverContent>
                      </Popover>
                    )}
                  />
                </div>
              </div>

              {/* API Error */}
              {createIssue.isError && (
                <div className="p-4 bg-red-50 border border-red-200 rounded-lg dark:bg-red-900/20 dark:border-red-800">
                  <p className="text-sm text-red-600 dark:text-red-400">
                    Something went wrong. Please try again.
                  </p>
                </div>
              )}
            </div>
          </form>
        </div>

        {/* Fixed footer with buttons */}
        <div className="px-6 py-4 border-t border-border flex justify-end gap-2 shrink-0">
          <Button
            type="button"
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={isPending}
          >
            Cancel
          </Button>
          <Button type="submit" form="create-issue-form" disabled={isPending}>
            {isPending ? "Creating..." : "Create Issue"}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default CreateIssueDialog;
