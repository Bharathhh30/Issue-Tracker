import { useState } from "react";
import { authService } from "../services/auth.service";

export const useForgotPassword = () => {
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const forgotPassword = async (email: string) => {
    setLoading(true);
    setError(null);
    setSuccess(false);
    try {
      await authService.forgotPassword(email);
      setSuccess(true);
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "Failed to send reset link";
      setError(errorMessage);
    }
  };

  return { forgotPassword, loading, success, error };
};
