import { getApiError, getApiStatus } from "@/lib/api-client";
import { authService } from "@/services/auth.service";
import type { RegisterPayload } from "@/types/auth";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

type RegisterFieldErrors = Partial<Record<"email" | "password" | "username", string>>;

export const useRegister = () => {
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<RegisterFieldErrors>({});

  const register = async (payload: RegisterPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);
    setFieldErrors({});

    try {
      await authService.register(payload);
      navigate("/login");
    } catch (err) {
      const status = getApiStatus(err);
      const message = getApiError(err, "Registration failed. Please try again.");
      if (status === 409) {
        setFieldErrors({ email: "An account with this email already exists" });
      } else if (status === 422) {
        // Surface Pydantic validation errors on the relevant field
        const lower = message.toLowerCase();
        if (lower.includes("password")) {
          setFieldErrors({ password: message });
        } else if (lower.includes("username")) {
          setFieldErrors({ username: message });
        } else if (lower.includes("email")) {
          setFieldErrors({ email: message });
        } else {
          setError(message);
        }
      } else {
        setError(message);
      }
    } finally {
      setIsLoading(false);
    }
  };

  return { register, isLoading, error, fieldErrors };
};
