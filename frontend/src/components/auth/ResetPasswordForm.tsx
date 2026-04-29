import { useResetPassword } from "@/hooks/useResetPassword";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";
import { z } from "zod";

// ── Zod Schema ──────────────────────────────────
const resetPasswordSchema = z
  .object({
    password: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .regex(/[A-Z]/, "Must contain at least one uppercase letter")
      .regex(/[a-z]/, "Must contain at least one lowercase letter")
      .regex(/[0-9]/, "Must contain at least one number")
      .regex(/[^A-Za-z0-9]/, "Must contain at least one special character"),
    confirmPassword: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type ResetPasswordFormValues = z.infer<typeof resetPasswordSchema>;

// ── Component ───────────────────────────────────
const ResetPasswordForm = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");

  const { resetPassword, isLoading, error, isSuccess } = useResetPassword();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ResetPasswordFormValues>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: {
      password: "",
      confirmPassword: "",
    },
  });

  const onSubmit = async (values: ResetPasswordFormValues): Promise<void> => {
    if (!token) return;
    await resetPassword({
      token,
      new_password: values.password,
    });
  };

  // ── No token in URL ──
  if (!token) {
    return (
      <div className="space-y-4 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-red-100 dark:bg-red-900">
          <span className="text-xl">⚠️</span>
        </div>
        <h3 className="text-lg font-medium text-zinc-900 dark:text-white">Invalid Reset Link</h3>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          This password reset link is invalid or has expired. Please request a new one.
        </p>
        <Link
          to="/forgot-password"
          className="inline-block text-sm font-medium text-amber-600 hover:text-amber-500 dark:text-amber-400"
        >
          Request new reset link
        </Link>
      </div>
    );
  }

  // ── Success state ──
  if (isSuccess) {
    return (
      <div className="space-y-4 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-green-100 dark:bg-green-900">
          <span className="text-xl">✅</span>
        </div>
        <h3 className="text-lg font-medium text-zinc-900 dark:text-white">
          Password Reset Successful
        </h3>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          Your password has been updated. You can now sign in with your new password.
        </p>
        <Link
          to="/login"
          className="inline-block text-sm font-medium text-amber-600 hover:text-amber-500 dark:text-amber-400"
        >
          Go to Sign In
        </Link>
      </div>
    );
  }

  // ── Form state ──
  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-5" noValidate>
      {/* API error banner */}
      {error && (
        <div className="rounded-md bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-800 p-3">
          <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
        </div>
      )}

      {/* New Password field */}
      <div className="space-y-2">
        <label
          htmlFor="reset-password"
          className="block text-sm font-medium text-zinc-700 dark:text-zinc-300"
        >
          New Password
        </label>
        <input
          id="reset-password"
          type="password"
          autoComplete="new-password"
          placeholder="••••••••"
          aria-describedby={errors.password ? "reset-password-error" : undefined}
          className="h-10 w-full rounded-md border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3 text-sm text-zinc-900 dark:text-white placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500 disabled:opacity-50"
          disabled={isLoading}
          {...register("password")}
        />
        {errors.password && (
          <p id="reset-password-error" className="text-sm text-red-500">
            {errors.password.message}
          </p>
        )}
        <p className="text-xs text-zinc-400 dark:text-zinc-500">
          Min 8 chars, uppercase, lowercase, number, and special character.
        </p>
      </div>

      {/* Confirm Password field */}
      <div className="space-y-2">
        <label
          htmlFor="reset-confirm-password"
          className="block text-sm font-medium text-zinc-700 dark:text-zinc-300"
        >
          Confirm New Password
        </label>
        <input
          id="reset-confirm-password"
          type="password"
          autoComplete="new-password"
          placeholder="••••••••"
          aria-describedby={errors.confirmPassword ? "reset-confirm-error" : undefined}
          className="h-10 w-full rounded-md border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3 text-sm text-zinc-900 dark:text-white placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500 disabled:opacity-50"
          disabled={isLoading}
          {...register("confirmPassword")}
        />
        {errors.confirmPassword && (
          <p id="reset-confirm-error" className="text-sm text-red-500">
            {errors.confirmPassword.message}
          </p>
        )}
      </div>

      {/* Submit button */}
      <button
        type="submit"
        disabled={isLoading}
        className="h-10 w-full rounded-md bg-amber-600 text-sm font-medium text-white hover:bg-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        {isLoading ? "Resetting..." : "Reset Password"}
      </button>
    </form>
  );
};

export default ResetPasswordForm;
