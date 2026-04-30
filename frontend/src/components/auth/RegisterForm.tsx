import { useRegister } from "@/hooks/useRegister";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";

const passwordRules = z
  .string()
  .min(10, "Must be at least 10 characters")
  .regex(/[A-Z]/, "Must contain an uppercase letter")
  .regex(/[a-z]/, "Must contain a lowercase letter")
  .regex(/[0-9]/, "Must contain a number")
  .regex(/[^A-Za-z0-9]/, "Must contain a special character");

const registerSchema = z
  .object({
    username: z
      .string()
      .min(3, "Must be at least 3 characters")
      .regex(/^[a-z0-9_]+$/, "Only lowercase letters, numbers, and underscores"),
    full_name: z.string().min(2, "Must be at least 2 characters"),
    email: z.string().email("Invalid email format"),
    password: passwordRules,
    confirmPassword: z.string().min(1, "Please confirm your password"),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type RegisterFormValues = z.infer<typeof registerSchema>;

const RegisterForm = () => {
  const { register: registerUser, isLoading, error, fieldErrors } = useRegister();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = async (values: RegisterFormValues) => {
    await registerUser({
      email: values.email.trim().toLowerCase(),
      password: values.password,
      username: values.username.trim().toLowerCase(),
      display_name: values.full_name.trim(),
    });
  };

  const inputClasses =
    "h-10 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 text-sm text-white placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-500";

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      {error && <p className="text-sm text-red-500 text-center">{error}</p>}
      <div className="space-y-1">
        <label
          htmlFor="username"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Username
        </label>
        <input
          id="username"
          {...register("username")}
          placeholder="e.g. john_doe"
          className={inputClasses}
          disabled={isLoading}
        />
        {(errors.username || fieldErrors.username) && (
          <p className="text-xs text-red-500">{errors.username?.message ?? fieldErrors.username}</p>
        )}
      </div>

      <div className="space-y-1">
        <label
          htmlFor="full_name"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Full Name
        </label>
        <input
          id="full_name"
          {...register("full_name")}
          placeholder="John Doe"
          className={inputClasses}
          disabled={isLoading}
        />
        {errors.full_name && <p className="text-xs text-red-500">{errors.full_name.message}</p>}
      </div>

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
        {(errors.email || fieldErrors.email) && (
          <p className="text-xs text-red-500">{errors.email?.message ?? fieldErrors.email}</p>
        )}
      </div>

      <div className="space-y-1">
        <label
          htmlFor="password"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Password
        </label>
        <div className="relative">
          <input
            id="password"
            {...register("password")}
            type={showPassword ? "text" : "password"}
            placeholder="Min 10 chars, uppercase, number, symbol"
            className={inputClasses}
            disabled={isLoading}
          />
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-200"
            tabIndex={-1}
          >
            {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>
        {(errors.password || fieldErrors.password) && (
          <p className="text-xs text-red-500">{errors.password?.message ?? fieldErrors.password}</p>
        )}
      </div>

      <div className="space-y-1">
        <label
          htmlFor="confirmPassword"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Confirm Password
        </label>
        <div className="relative">
          <input
            id="confirmPassword"
            {...register("confirmPassword")}
            type={showConfirmPassword ? "text" : "password"}
            placeholder="Re-enter your password"
            className={inputClasses}
            disabled={isLoading}
          />
          <button
            type="button"
            onClick={() => setShowConfirmPassword(!showConfirmPassword)}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-200"
            tabIndex={-1}
          >
            {showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>
        {errors.confirmPassword && (
          <p className="text-xs text-red-500">{errors.confirmPassword.message}</p>
        )}
      </div>

      <button
        type="submit"
        disabled={isLoading}
        className="h-10 w-full rounded-md bg-amber-600 text-sm font-bold text-white hover:bg-amber-500 disabled:opacity-50 mt-2"
      >
        {isLoading ? "Creating account..." : "Register"}
      </button>

      <p className="text-center text-sm text-zinc-500">
        Already have an account?{" "}
        <Link to="/login" className="text-amber-500 hover:underline">
          Sign In
        </Link>
      </p>
    </form>
  );
};

export default RegisterForm;
