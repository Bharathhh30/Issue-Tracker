import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { authService } from "../services/auth.service";

export const useResetPassword = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const resetPassword = async (token: string, password: string) => {
    setLoading(true);
    setError(null);
    try {
      await authService.resetPassword(token, password);
      navigate("/login");
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Password reset failed";
      setError(errorMessage);
    }
  };

  return { resetPassword, loading, error };
};
