import { zodResolver } from "@hookform/resolvers/zod";
import type React from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { useLogin } from "../../hooks/useLogin";
import { type LoginInput, loginSchema } from "../../utils/validation";

export const LoginForm: React.FC = () => {
  const { login, loading, error: apiError } = useLogin();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginInput>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = (data: LoginInput) => {
    login(data.email, data.password);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      {apiError && <div className="error">{apiError}</div>}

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

      <button type="submit" disabled={loading}>
        {loading ? "Logging in..." : "Login"}
      </button>

      <div className="auth-links">
        <Link to="/register">Create account</Link>
        <Link to="/forgot-password">Forgot password?</Link>
      </div>
    </form>
  );
};
