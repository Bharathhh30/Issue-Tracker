import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useUpdateProject } from "@/hooks/useUpdateProject";
import { scaleIn } from "@/lib/motion";
import type { Project } from "@/types/project";
import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import { Loader2 } from "lucide-react";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const editProjectSchema = z.object({
  name: z.string().min(1, "Name is required").max(255, "Name must be 255 characters or less"),
  description: z
    .string()
    .max(5000, "Description must be 5000 characters or less")
    .optional()
    .or(z.literal("")),
});

type EditProjectForm = z.infer<typeof editProjectSchema>;

interface EditProjectDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  project: Project;
  onProjectUpdated?: (project: Project) => void;
}

const EditProjectDialog = ({
  open,
  onOpenChange,
  project,
  onProjectUpdated,
}: EditProjectDialogProps) => {
  const updateProject = useUpdateProject(project.id, {
    onSuccess: (updatedProject) => {
      onProjectUpdated?.(updatedProject);
      onOpenChange(false);
    },
  });

  const form = useForm<EditProjectForm>({
    resolver: zodResolver(editProjectSchema),
    defaultValues: {
      name: project.name,
      description: project.description || "",
    },
  });

  // Reset form when project changes (dialog opens with different project)
  useEffect(() => {
    form.reset({
      name: project.name,
      description: project.description || "",
    });
  }, [project, form]);

  // Reset form when dialog closes
  useEffect(() => {
    if (!open) {
      form.reset({
        name: project.name,
        description: project.description || "",
      });
    }
  }, [open, form, project]);

  const onSubmit = async (data: EditProjectForm) => {
    try {
      await updateProject.mutateAsync({
        name: data.name.trim(),
        description: data.description?.trim() || undefined,
      });
      // Success is handled by the mutation's onSuccess callback
    } catch (_error) {
      // Error handling is managed by the mutation
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <AnimatePresence>
        {open && (
          <DialogContent className="sm:max-w-lg p-0 overflow-hidden">
            <motion.div {...scaleIn}>
              <DialogHeader className="px-6 pt-6">
                <DialogTitle className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                  Edit Project
                </DialogTitle>
                <DialogDescription className="text-sm text-zinc-500 dark:text-zinc-400">
                  Update your project details.
                </DialogDescription>
              </DialogHeader>

              {/* API Error Display */}
              {updateProject.error && (
                <div className="px-6 py-2">
                  <p className="text-sm text-red-500 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-md px-3 py-2">
                    {updateProject.error.message || "Failed to update project. Please try again."}
                  </p>
                </div>
              )}

              <Form {...form}>
                <form onSubmit={form.handleSubmit(onSubmit)} className="px-6 pb-6 pt-4 space-y-5">
                  {/* Name */}
                  <FormField
                    control={form.control}
                    name="name"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                          Name <span className="text-red-500 ml-0.5">*</span>
                        </FormLabel>
                        <FormControl>
                          <Input
                            placeholder="e.g. Backend Service"
                            {...field}
                            className="h-10 bg-zinc-50 dark:bg-zinc-800/50 border-zinc-200 dark:border-zinc-700 focus-visible:ring-amber-500 focus-visible:border-amber-500"
                          />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  {/* Description */}
                  <FormField
                    control={form.control}
                    name="description"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                          Description
                        </FormLabel>
                        <FormControl>
                          <Textarea
                            placeholder="What is this project about?"
                            rows={3}
                            {...field}
                            className="bg-zinc-50 dark:bg-zinc-800/50 border-zinc-200 dark:border-zinc-700 focus-visible:ring-amber-500 focus-visible:border-amber-500 resize-none"
                          />
                        </FormControl>
                        <FormMessage />
                        <p className="text-xs text-zinc-400 dark:text-zinc-500">
                          Optional. Maximum 5000 characters.
                        </p>
                      </FormItem>
                    )}
                  />

                  {/* Actions */}
                  <div className="flex justify-end gap-3 pt-2">
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => onOpenChange(false)}
                      disabled={updateProject.isPending}
                      className="border-zinc-200 dark:border-zinc-700"
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      disabled={updateProject.isPending}
                      className="bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md transition-all duration-150"
                    >
                      {updateProject.isPending && <Loader2 className="size-4 mr-2 animate-spin" />}
                      {updateProject.isPending ? "Saving..." : "Save Changes"}
                    </Button>
                  </div>
                </form>
              </Form>
            </motion.div>
          </DialogContent>
        )}
      </AnimatePresence>
    </Dialog>
  );
};

export default EditProjectDialog;
