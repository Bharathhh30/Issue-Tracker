import { zodResolver } from "@hookform/resolvers/zod";
import type React from "react";
import { useForm } from "react-hook-form";
import { useSearchParams } from "react-router-dom";
import { useResetPassword } from "../../hooks/useResetPassword";
import { type ResetPasswordInput, resetPasswordSchema } from "../../utils/validation";

export const ResetPasswordForm: React.FC = () => {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const { resetPassword, loading, error: apiError } = useResetPassword();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ResetPasswordInput>({
    resolver: zodResolver(resetPasswordSchema),
  });

  const onSubmit = (data: ResetPasswordInput) => {
    resetPassword(token, data.password);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      {apiError && <div className="error">{apiError}</div>}

      <p>Enter your new password below.</p>

      <div className="form-group">
        <input
          {...register("password")}
          type="password"
          placeholder="New Password"
          className={errors.password ? "input-error" : ""}
        />
        {errors.password && <span className="error-text">{errors.password.message}</span>}
      </div>

      <div className="form-group">
        <input
          {...register("confirmPassword")}
          type="password"
          placeholder="Confirm New Password"
          className={errors.confirmPassword ? "input-error" : ""}
        />
        {errors.confirmPassword && (
          <span className="error-text">{errors.confirmPassword.message}</span>
        )}
      </div>

      <button type="submit" disabled={loading}>
        {loading ? "Resetting..." : "Reset Password"}
      </button>
    </form>
  );
};
