import { authService } from "@/services/auth.service";
import type { ResetPasswordPayload } from "@/types/auth";
import { useState } from "react";

export const useResetPassword = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSuccess, setIsSuccess] = useState(false);

  const resetPassword = async (payload: ResetPasswordPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);
    setIsSuccess(false);

    try {
      await authService.resetPassword(payload);
      setIsSuccess(true);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to reset password. Please try again.";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  };

  return { resetPassword, isLoading, error, isSuccess };
};
