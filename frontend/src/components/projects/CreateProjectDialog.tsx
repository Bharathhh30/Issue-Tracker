"use client";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useCreateProject } from "@/hooks/useCreateProject";
import { scaleIn } from "@/lib/motion";
import { cn } from "@/lib/utils";
import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import { Loader2, Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";

const createProjectSchema = z.object({
  name: z
    .string()
    .min(1, "Project name is required")
    .max(255, "Name must be 255 characters or less"),
  description: z.string().max(5000, "Description must be 5000 characters or less").optional(),
  key_prefix: z
    .string()
    .min(2, "Key must be 2-10 uppercase letters")
    .max(10, "Key must be 2-10 uppercase letters")
    .regex(/^[A-Z]{2,10}$/, "Key must be 2-10 uppercase letters (A-Z only)"),
});

type CreateProjectFormValues = z.infer<typeof createProjectSchema>;

interface CreateProjectDialogProps {
  className?: string;
}

const CreateProjectDialog = ({ className }: CreateProjectDialogProps) => {
  const [open, setOpen] = useState(false);
  const createProject = useCreateProject();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreateProjectFormValues>({
    resolver: zodResolver(createProjectSchema),
    defaultValues: {
      name: "",
      description: "",
      key_prefix: "",
    },
  });

  const onSubmit = async (values: CreateProjectFormValues) => {
    await createProject.mutateAsync({
      name: values.name,
      description: values.description || null,
      key_prefix: values.key_prefix,
    });
    reset();
    setOpen(false);
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button
          className={cn(
            "bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md transition-all duration-150 hover:scale-[1.02] active:scale-[0.98]",
            className
          )}
        >
          <Plus className="size-4 mr-2" />
          New Project
        </Button>
      </DialogTrigger>

      <AnimatePresence>
        {open && (
          <DialogContent className="sm:max-w-lg p-0 overflow-hidden" asChild forceMount>
            <motion.div {...scaleIn}>
              <DialogHeader className="px-6 pt-6">
                <DialogTitle className="text-lg font-semibold text-zinc-900 dark:text-zinc-100">
                  Create Project
                </DialogTitle>
                <DialogDescription className="text-sm text-zinc-500 dark:text-zinc-400">
                  Projects organize your issues and team members.
                </DialogDescription>
              </DialogHeader>

              <form onSubmit={handleSubmit(onSubmit)} className="px-6 pb-6 pt-4 space-y-5">
                {/* Name */}
                <div className="space-y-2">
                  <Label
                    htmlFor="project-name"
                    className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase"
                  >
                    Name <span className="text-red-500 ml-0.5">*</span>
                  </Label>
                  <Input
                    id="project-name"
                    placeholder="e.g. Backend Service"
                    {...register("name")}
                    aria-describedby="name-error"
                    className="h-10 bg-zinc-50 dark:bg-zinc-800/50 border-zinc-200 dark:border-zinc-700 focus-visible:ring-amber-500 focus-visible:border-amber-500"
                  />
                  {errors.name && (
                    <p id="name-error" className="text-xs text-red-500">
                      {errors.name.message}
                    </p>
                  )}
                </div>

                {/* Key Prefix */}
                <div className="space-y-2">
                  <Label
                    htmlFor="project-key"
                    className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase"
                  >
                    Key Prefix <span className="text-red-500 ml-0.5">*</span>
                  </Label>
                  <Input
                    id="project-key"
                    placeholder="e.g. BE"
                    {...register("key_prefix")}
                    aria-describedby="key-error"
                    className="h-10 font-mono uppercase bg-zinc-50 dark:bg-zinc-800/50 border-zinc-200 dark:border-zinc-700 focus-visible:ring-amber-500 focus-visible:border-amber-500"
                  />
                  {errors.key_prefix && (
                    <p id="key-error" className="text-xs text-red-500">
                      {errors.key_prefix.message}
                    </p>
                  )}
                  <p className="text-xs text-zinc-400 dark:text-zinc-500">
                    2-10 uppercase letters. Used as issue prefix (e.g. BE-001).
                  </p>
                </div>

                {/* Description */}
                <div className="space-y-2">
                  <Label
                    htmlFor="project-desc"
                    className="text-xs font-medium text-zinc-600 dark:text-zinc-400 tracking-wide uppercase"
                  >
                    Description
                  </Label>
                  <Textarea
                    id="project-desc"
                    placeholder="What is this project about?"
                    rows={3}
                    {...register("description")}
                    aria-describedby="desc-error"
                    className="bg-zinc-50 dark:bg-zinc-800/50 border-zinc-200 dark:border-zinc-700 focus-visible:ring-amber-500 focus-visible:border-amber-500 resize-none"
                  />
                  {errors.description && (
                    <p id="desc-error" className="text-xs text-red-500">
                      {errors.description.message}
                    </p>
                  )}
                </div>

                {/* Actions */}
                <div className="flex justify-end gap-3 pt-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setOpen(false)}
                    className="border-zinc-200 dark:border-zinc-700"
                  >
                    Cancel
                  </Button>
                  <Button
                    type="submit"
                    disabled={createProject.isPending}
                    className="bg-amber-600 hover:bg-amber-700 active:bg-amber-800 text-white shadow-sm hover:shadow-md transition-all duration-150"
                  >
                    {createProject.isPending && <Loader2 className="size-4 mr-2 animate-spin" />}
                    Create Project
                  </Button>
                </div>
              </form>
            </motion.div>
          </DialogContent>
        )}
      </AnimatePresence>
    </Dialog>
  );
};

export default CreateProjectDialog;
