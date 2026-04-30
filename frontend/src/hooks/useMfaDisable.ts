import { getApiError, getApiStatus } from "@/lib/api-client";
import { mfaService } from "@/services/mfa.service";
import { useState } from "react";

export const useMfaDisable = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSuccess, setIsSuccess] = useState(false);

  const disableMfa = async (password: string, code: string) => {
    setIsLoading(true);
    setError(null);
    setIsSuccess(false);

    try {
      await mfaService.disable({ password, code });
      setIsSuccess(true);
    } catch (err) {
      const status = getApiStatus(err);
      if (status === 400) {
        setError("Invalid code or MFA is not enabled.");
      } else if (status === 401) {
        setError("Wrong password.");
      } else if (status === 429) {
        setError("Too many attempts. Please wait 5 minutes.");
      } else {
        setError(getApiError(err, "Failed to disable MFA."));
      }
    } finally {
      setIsLoading(false);
    }
  };

  const reset = () => {
    setError(null);
    setIsSuccess(false);
  };

  return { disableMfa, isLoading, error, isSuccess, reset };
};
