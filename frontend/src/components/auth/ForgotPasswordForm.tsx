import { zodResolver } from "@hookform/resolvers/zod";
import type React from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { useForgotPassword } from "../../hooks/useForgotPassword";
import { type ForgotPasswordInput, forgotPasswordSchema } from "../../utils/validation";

export const ForgotPasswordForm: React.FC = () => {
  const { forgotPassword, loading, success, error: apiError } = useForgotPassword();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ForgotPasswordInput>({
    resolver: zodResolver(forgotPasswordSchema),
  });

  const onSubmit = (data: ForgotPasswordInput) => {
    forgotPassword(data.email);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      {apiError && <div className="error">{apiError}</div>}
      {success && <div className="success">Reset link sent! Check your email.</div>}

      <p>Enter your email to receive a password reset link.</p>

      <div className="form-group">
        <input
          {...register("email")}
          type="email"
          placeholder="Email"
          className={errors.email ? "input-error" : ""}
        />
        {errors.email && <span className="error-text">{errors.email.message}</span>}
      </div>

      <button type="submit" disabled={loading || success}>
        {loading ? "Sending..." : "Send Reset Link"}
      </button>

      <div className="auth-links">
        <Link to="/login">Back to Login</Link>
      </div>
    </form>
  );
};
