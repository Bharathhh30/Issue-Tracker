import { authService } from "@/services/auth.service";
import type { RegisterPayload } from "@/types/auth";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

export const useRegister = () => {
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const register = async (payload: RegisterPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);

    try {
      await authService.register(payload);
      // We removed the localStorage.setItem call here
      navigate("/login"); // Redirect to login instead of dashboard
    } catch (err) {
      const message = err instanceof Error ? err.message : "Registration failed. Please try again.";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  };

  return { register, isLoading, error };
};
