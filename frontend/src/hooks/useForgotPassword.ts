import { getApiError } from "@/lib/api-client";
import { authService } from "@/services/auth.service";
import type { ForgotPasswordPayload } from "@/types/auth";
import { useState } from "react";

export const useForgotPassword = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSuccess, setIsSuccess] = useState(false);

  const forgotPassword = async (payload: ForgotPasswordPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);
    setIsSuccess(false);

    try {
      await authService.forgotPassword(payload);
      setIsSuccess(true);
    } catch (err) {
      setError(getApiError(err, "Something went wrong. Please try again."));
    } finally {
      setIsLoading(false);
    }
  };

  return { forgotPassword, isLoading, error, isSuccess };
};
