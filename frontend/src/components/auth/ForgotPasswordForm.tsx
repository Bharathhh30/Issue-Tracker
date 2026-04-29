import { useForgotPassword } from "@/hooks/useForgotPassword";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";

const forgotPasswordSchema = z.object({
  email: z.string().email("Invalid email format"),
});

type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>;

const ForgotPasswordForm = () => {
  const { forgotPassword, isLoading, error, isSuccess } = useForgotPassword();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotPasswordFormValues>({
    resolver: zodResolver(forgotPasswordSchema),
  });

  const onSubmit = async (values: ForgotPasswordFormValues) => {
    await forgotPassword({ email: values.email.toLowerCase() });
  };

  const inputClasses =
    "h-10 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 text-sm text-white placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-500";

  if (isSuccess) {
    return (
      <div className="text-center py-4">
        <h3 className="text-lg font-bold text-white mb-2">Check your email</h3>
        <p className="text-sm text-zinc-400 mb-6">
          We've sent a password reset link to your email address.
        </p>
        <Link to="/login" className="text-sm text-amber-500 hover:underline">
          Back to Login
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      {error && <p className="text-sm text-red-500 text-center">{error}</p>}
      <div className="space-y-1">
        <label
          htmlFor="email"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Email
        </label>
        <input
          id="email"
          {...register("email")}
          type="email"
          placeholder="you@example.com"
          className={inputClasses}
          disabled={isLoading}
        />
        {errors.email && <p className="text-xs text-red-500">{errors.email.message}</p>}
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="h-10 w-full rounded-md bg-amber-600 text-sm font-bold text-white hover:bg-amber-500 disabled:opacity-50 mt-2"
      >
        {isLoading ? "Sending..." : "Send Reset Link"}
      </button>

      <div className="text-center">
        <Link to="/login" className="text-sm text-zinc-500 hover:text-white">
          Back to Login
        </Link>
      </div>
    </form>
  );
};

export default ForgotPasswordForm;
