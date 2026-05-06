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
import { MultiStepLoader } from "@/components/ui/multi-step-loader";
import { Textarea } from "@/components/ui/textarea";
import { useCreateProject } from "@/hooks/useCreateProject";
import { scaleIn } from "@/lib/motion";
import type { Project } from "@/types/project";
import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const createProjectSchema = z.object({
  name: z.string().min(1, "Name is required").max(255, "Name must be 255 characters or less"),
  key_prefix: z
    .string()
    .regex(
      /^[A-Z]{2,10}$/,
      "Must be 2–10 uppercase letters only (no numbers or special characters)"
    ),
  description: z
    .string()
    .max(5000, "Description must be 5000 characters or less")
    .optional()
    .or(z.literal("")),
});

type CreateProjectForm = z.infer<typeof createProjectSchema>;

interface CreateProjectDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onProjectCreated?: (project: Project) => void;
}

const CreateProjectDialog = ({
  open,
  onOpenChange,
  onProjectCreated,
}: CreateProjectDialogProps) => {
  const [creating, setCreating] = useState(false);

  const loadingStates = [
    { text: "Setting up project name..." },
    { text: "Configuring description..." },
    { text: "Generating issue key prefix..." },
    { text: "Creating your project..." },
    { text: "Project ready!" },
  ];

  const createProject = useCreateProject({
    onSuccess: (project) => {
      // Wait for all loading steps to complete before closing
      setTimeout(
        () => {
          setCreating(false);
          onProjectCreated?.(project);
          onOpenChange(false);
        },
        loadingStates.length * 900 - 500
      );
    },
  });

  const form = useForm<CreateProjectForm>({
    resolver: zodResolver(createProjectSchema),
    defaultValues: {
      name: "",
      key_prefix: "",
      description: "",
    },
  });

  // Reset form when dialog closes
  useEffect(() => {
    if (!open) {
      form.reset();
      setCreating(false);
    }
  }, [open, form]);

  const handleKeyPrefixChange = (value: string) => {
    const uppercased = value.toUpperCase();
    form.setValue("key_prefix", uppercased);
  };

  const onSubmit = async (data: CreateProjectForm) => {
    try {
      setCreating(true);
      await createProject.mutateAsync({
        name: data.name.trim(),
        description: data.description?.trim() || undefined,
        key_prefix: data.key_prefix.trim(),
      });
      // Success is handled by the mutation's onSuccess callback
    } catch (_error) {
      // Error handling is managed by the mutation
      setCreating(false);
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
                  Create Project
                </DialogTitle>
                <DialogDescription className="text-sm text-zinc-500 dark:text-zinc-400">
                  Projects organize your issues and team members.
                </DialogDescription>
              </DialogHeader>

              {/* API Error Display */}
              {createProject.error && (
                <div className="px-6 py-2">
                  <p className="text-sm text-red-500 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-md px-3 py-2">
                    {createProject.error.message || "Failed to create project. Please try again."}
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

                  {/* Key Prefix */}
                  <FormField
                    control={form.control}
                    name="key_prefix"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase">
                          Key Prefix <span className="text-red-500 ml-0.5">*</span>
                        </FormLabel>
                        <FormControl>
                          <Input
                            placeholder="e.g. PROJ"
                            {...field}
                            onChange={(e) => handleKeyPrefixChange(e.target.value)}
                            className="h-10 font-mono uppercase bg-zinc-50 dark:bg-zinc-800/50 border-zinc-200 dark:border-zinc-700 focus-visible:ring-amber-500 focus-visible:border-amber-500"
                          />
                        </FormControl>
                        <FormMessage />
                        <p className="text-xs text-zinc-400 dark:text-zinc-500">
                          2–10 uppercase letters only (e.g. PROJ). Used as issue prefix like PROJ
                        </p>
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
                      disabled={createProject.isPending || creating}
                      className="border-zinc-200 dark:border-zinc-700"
                    >
                      Cancel
                    </Button>
                    <Button
                      type="submit"
                      disabled={createProject.isPending || creating}
                      className="bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md transition-all duration-150"
                    >
                      {(createProject.isPending || creating) && (
                        <Loader2 className="size-4 mr-2 animate-spin" />
                      )}
                      {createProject.isPending || creating ? "Creating..." : "Create Project"}
                    </Button>
                  </div>
                </form>
              </Form>
            </motion.div>
          </DialogContent>
        )}
      </AnimatePresence>

      {/* MultiStepLoader - renders as fullscreen overlay */}
      <MultiStepLoader
        loadingStates={loadingStates}
        loading={creating}
        duration={900}
        loop={false}
      />
    </Dialog>
  );
};

export default CreateProjectDialog;
