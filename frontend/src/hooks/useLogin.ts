import { getApiError, getApiStatus } from "@/lib/api-client";
import { authService } from "@/services/auth.service";
import { useAuthStore } from "@/store/authStore";
import type { LoginPayload } from "@/types/auth";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

type LoginFieldErrors = Partial<Record<"email" | "password", string>>;

export const useLogin = () => {
  const navigate = useNavigate();
  const setAccessToken = useAuthStore((s) => s.setAccessToken);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<LoginFieldErrors>({});

  const login = async (payload: LoginPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);
    setFieldErrors({});

    try {
      const response = await authService.login(payload);
      setAccessToken(response.access_token);
      navigate("/dashboard");
    } catch (err) {
      const status = getApiStatus(err);
      const message = getApiError(err, "Login failed. Please try again.");
      if (status === 401 || status === 422) {
        setFieldErrors({ password: "Invalid email or password" });
      } else {
        setError(message);
      }
    } finally {
      setIsLoading(false);
    }
  };

  return { login, isLoading, error, fieldErrors };
};
