import { authService } from "@/services/auth.service";
import type { LoginPayload } from "@/types/auth";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

export const useLogin = () => {
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const login = async (payload: LoginPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await authService.login(payload);
      localStorage.setItem("access_token", response.access_token);
      navigate("/");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Login failed. Please try again.";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  };

  return { login, isLoading, error };
};
