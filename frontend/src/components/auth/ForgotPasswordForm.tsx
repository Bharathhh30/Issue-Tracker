import { useForgotPassword } from "@/hooks/useForgotPassword";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";

// ── Zod Schema ──────────────────────────────────
const forgotPasswordSchema = z.object({
  email: z.string().min(1, "Email is required").email("Invalid email format"),
});

type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>;

// ── Component ───────────────────────────────────
const ForgotPasswordForm = () => {
  const { forgotPassword, isLoading, error, isSuccess } = useForgotPassword();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotPasswordFormValues>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: {
      email: "",
    },
  });

  const onSubmit = async (values: ForgotPasswordFormValues): Promise<void> => {
    await forgotPassword(values);
  };

  // ── Success state: swap form for confirmation message ──
  if (isSuccess) {
    return (
      <div className="space-y-4 text-center">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-green-100 dark:bg-green-900">
          <span className="text-xl">✉️</span>
        </div>
        <h3 className="text-lg font-medium text-zinc-900 dark:text-white">Check your email</h3>
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          If an account exists with that email, we&apos;ve sent a password reset link.
        </p>
        <Link
          to="/login"
          className="inline-block text-sm font-medium text-amber-600 hover:text-amber-500 dark:text-amber-400"
        >
          Back to Sign In
        </Link>
      </div>
    );
  }

  // ── Form state ──
  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-6" noValidate>
      {/* API error banner */}
      {error && (
        <div className="rounded-md bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-800 p-3">
          <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
        </div>
      )}

      {/* Email field */}
      <div className="space-y-2">
        <label
          htmlFor="forgot-email"
          className="block text-sm font-medium text-zinc-700 dark:text-zinc-300"
        >
          Email
        </label>
        <input
          id="forgot-email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          aria-describedby={errors.email ? "forgot-email-error" : undefined}
          className="h-10 w-full rounded-md border border-zinc-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 px-3 text-sm text-zinc-900 dark:text-white placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500 disabled:opacity-50"
          disabled={isLoading}
          {...register("email")}
        />
        {errors.email && (
          <p id="forgot-email-error" className="text-sm text-red-500">
            {errors.email.message}
          </p>
        )}
      </div>

      {/* Submit button */}
      <button
        type="submit"
        disabled={isLoading}
        className="h-10 w-full rounded-md bg-amber-600 text-sm font-medium text-white hover:bg-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        {isLoading ? "Sending..." : "Send Reset Link"}
      </button>

      {/* Back to login */}
      <p className="text-center text-sm text-zinc-500 dark:text-zinc-400">
        Remember your password?{" "}
        <Link
          to="/login"
          className="font-medium text-amber-600 hover:text-amber-500 dark:text-amber-400"
        >
          Sign in
        </Link>
      </p>
    </form>
  );
};

export default ForgotPasswordForm;
