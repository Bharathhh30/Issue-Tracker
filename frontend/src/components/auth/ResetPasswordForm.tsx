import { useResetPassword } from "@/hooks/useResetPassword";
import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { z } from "zod";

const resetPasswordSchema = z
  .object({
    password: z.string().min(10, "Password must be at least 10 characters"),
    confirmPassword: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type ResetPasswordFormValues = z.infer<typeof resetPasswordSchema>;

const ResetPasswordForm = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token");
  const { resetPassword, isLoading, error, isSuccess } = useResetPassword();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ResetPasswordFormValues>({
    resolver: zodResolver(resetPasswordSchema),
  });

  useEffect(() => {
    if (isSuccess) {
      const timer = setTimeout(() => navigate("/login"), 2000);
      return () => clearTimeout(timer);
    }
  }, [isSuccess, navigate]);

  const onSubmit = async (values: ResetPasswordFormValues) => {
    if (!token) return;
    await resetPassword({ token, new_password: values.password });
  };

  const inputClasses =
    "h-10 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 text-sm text-white placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-500";

  if (!token) {
    return (
      <div className="text-center py-4">
        <p className="text-sm text-red-500 mb-4">Invalid or missing reset token.</p>
        <Link to="/forgot-password" className="text-sm text-amber-500 hover:underline">
          Request a new link
        </Link>
      </div>
    );
  }

  if (isSuccess) {
    return (
      <div className="text-center py-4">
        <h3 className="text-lg font-bold text-white mb-2">Password updated!</h3>
        <p className="text-sm text-zinc-400">Redirecting to login...</p>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      {error && <p className="text-sm text-red-500 text-center">{error}</p>}
      <div className="space-y-1">
        <label
          htmlFor="password"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          New Password
        </label>
        <input
          id="password"
          {...register("password")}
          type="password"
          placeholder="Min 10 chars, uppercase, number, symbol"
          className={inputClasses}
          disabled={isLoading}
        />
        {errors.password && <p className="text-xs text-red-500">{errors.password.message}</p>}
      </div>

      <div className="space-y-1">
        <label
          htmlFor="confirmPassword"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Confirm Password
        </label>
        <input
          id="confirmPassword"
          {...register("confirmPassword")}
          type="password"
          placeholder="Re-enter your password"
          className={inputClasses}
          disabled={isLoading}
        />
        {errors.confirmPassword && (
          <p className="text-xs text-red-500">{errors.confirmPassword.message}</p>
        )}
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="h-10 w-full rounded-md bg-amber-600 text-sm font-bold text-white hover:bg-amber-500 disabled:opacity-50 mt-2"
      >
        {isLoading ? "Updating..." : "Reset Password"}
      </button>
    </form>
  );
};

export default ResetPasswordForm;
