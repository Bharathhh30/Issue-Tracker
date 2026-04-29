import { zodResolver } from "@hookform/resolvers/zod";
import type React from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { useRegister } from "../../hooks/useRegister";
import { type RegisterInput, registerSchema } from "../../utils/validation";

export const RegisterForm: React.FC = () => {
  const { register: registerApi, loading, error: apiError } = useRegister();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterInput>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = (data: RegisterInput) => {
    registerApi(data.email, data.username, data.password);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      {apiError && <div className="error">{apiError}</div>}

      <div className="form-group">
        <input
          {...register("username")}
          type="text"
          placeholder="Username"
          className={errors.username ? "input-error" : ""}
        />
        {errors.username && <span className="error-text">{errors.username.message}</span>}
      </div>

      <div className="form-group">
        <input
          {...register("email")}
          type="email"
          placeholder="Email"
          className={errors.email ? "input-error" : ""}
        />
        {errors.email && <span className="error-text">{errors.email.message}</span>}
      </div>

      <div className="form-group">
        <input
          {...register("password")}
          type="password"
          placeholder="Password"
          className={errors.password ? "input-error" : ""}
        />
        {errors.password && <span className="error-text">{errors.password.message}</span>}
      </div>

      <div className="form-group">
        <input
          {...register("confirmPassword")}
          type="password"
          placeholder="Confirm Password"
          className={errors.confirmPassword ? "input-error" : ""}
        />
        {errors.confirmPassword && (
          <span className="error-text">{errors.confirmPassword.message}</span>
        )}
      </div>

      <button type="submit" disabled={loading}>
        {loading ? "Registering..." : "Register"}
      </button>

      <div className="auth-links">
        <Link to="/login">Already have an account? Login</Link>
      </div>
    </form>
  );
};
