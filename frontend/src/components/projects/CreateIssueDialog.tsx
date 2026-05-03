import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import MDEditor from "@uiw/react-md-editor";
import { useTheme } from "next-themes";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Calendar } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Calendar as CalendarIcon, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { useCreateIssue } from "@/hooks/useCreateIssue";
import { useIssueStatuses } from "@/hooks/useIssueStatuses";
import { useIssuePriorities } from "@/hooks/useIssuePriorities";
import type { Issue } from "@/types/issue";
import { motion } from "framer-motion";
import { scaleIn } from "@/lib/motion";
import { format } from "date-fns";
import { cn } from "@/lib/utils";

const schema = z.object({
  title: z.string().min(1, "Title is required").max(255),
  description: z.string().max(10000).optional(),
  status_id: z.string().min(1, "Status is required"),
  priority_id: z.string().min(1, "Priority is required"),
  story_points: z
    .number()
    .int()
    .optional()
    .refine(
      (v) => v === undefined || [1, 2, 3, 5, 8, 13].includes(v),
      { message: "Must be 1, 2, 3, 5, 8, or 13" }
    ),
  due_date: z.date().optional(),
});

type FormData = z.infer<typeof schema>;

interface CreateIssueDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectId: string;
  onIssueCreated?: (issue: Issue) => void;
}

const CreateIssueDialog = ({ open, onOpenChange, projectId, onIssueCreated }: CreateIssueDialogProps) => {
  const { resolvedTheme } = useTheme();
  
  const { data: statuses = [], isLoading: statusesLoading } = useIssueStatuses();
  const { data: priorities = [], isLoading: prioritiesLoading } = useIssuePriorities();
  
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
    },
  });

  const createIssue = useCreateIssue({
    onSuccess: (issue) => {
      toast.success("Issue created successfully");
      onIssueCreated?.(issue);
      onOpenChange(false);
      reset();
    },
  });

  const onSubmit = (values: FormData) => {
    createIssue.mutate({
      project_id: projectId,
      title: values.title,
      description: values.description || null,
      status_id: values.status_id,
      priority_id: values.priority_id,
      story_points: values.story_points ?? null,
      due_date: values.due_date ? format(values.due_date, "yyyy-MM-dd") : null,
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl bg-white border border-zinc-200 rounded-2xl shadow-[0_4px_16px_rgba(0,0,0,0.10)] dark:bg-zinc-900 dark:border-zinc-800 dark:shadow-none">
        <motion.div {...scaleIn}>
          <DialogHeader>
            <DialogTitle className="text-xl font-semibold text-zinc-900 dark:text-zinc-100">
              Create Issue
            </DialogTitle>
          </DialogHeader>

              <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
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
                  {errors.title && (
                    <p className="text-xs text-red-500">{errors.title.message}</p>
                  )}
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
                          height={250}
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
                    <Select onValueChange={(v) => setValue("status_id", v)} value={watch("status_id")}>
                      <SelectTrigger>
                        <SelectValue placeholder={statusesLoading ? "Loading..." : "Select status"} />
                      </SelectTrigger>
                      <SelectContent>
                        {statuses.map((s) => (
                          <SelectItem key={s.id} value={s.id}>{s.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {errors.status_id && <p className="text-xs text-destructive">{errors.status_id.message}</p>}
                  </div>

                  {/* Priority Field */}
                  <div className="space-y-2">
                    <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                      Priority <span className="text-red-500 ml-0.5">*</span>
                    </Label>
                    <Select onValueChange={(v) => setValue("priority_id", v)} value={watch("priority_id")}>
                      <SelectTrigger>
                        <SelectValue placeholder={prioritiesLoading ? "Loading..." : "Select priority"} />
                      </SelectTrigger>
                      <SelectContent>
                        {priorities.map((p) => (
                          <SelectItem key={p.id} value={p.id}>
                            <div className="flex items-center gap-2">
                              <span className="size-2 rounded-full inline-block shrink-0" style={{ backgroundColor: p.color_hex }} />
                              {p.label}
                            </div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {errors.priority_id && <p className="text-xs text-destructive">{errors.priority_id.message}</p>}
                  </div>
                </div>

                {/* Two-column row: Story Points and Due Date */}
                <div className="grid grid-cols-2 gap-4">
                  {/* Story Points — existing field, keep as-is */}
                  <div className="space-y-2">
                    <Label className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                      Story Points
                    </Label>
                    <Select onValueChange={(value) => setValue("story_points", value === "none" ? undefined : parseInt(value))}>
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

                  {/* Due Date — new field */}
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

                <DialogFooter className="gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => onOpenChange(false)}
                    className="border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 shadow-sm hover:shadow transition-all duration-150 dark:border-zinc-700 dark:bg-zinc-800 dark:hover:bg-zinc-750 dark:text-zinc-200"
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    disabled={createIssue.isPending}
                    className="bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md transition-all duration-150 hover:scale-[1.02] active:scale-[0.98]"
                  >
                    {createIssue.isPending && (
                      <Loader2 className="animate-spin size-4 mr-2" />
                    )}
                    {createIssue.isPending ? "Creating..." : "Create Issue"}
                  </Button>
                </DialogFooter>
              </form>
            </motion.div>
          </DialogContent>
        </Dialog>
      );
    };

export default CreateIssueDialog;