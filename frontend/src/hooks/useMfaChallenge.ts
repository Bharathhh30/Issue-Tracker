import { getApiError, getApiStatus } from "@/lib/api-client";
import { mfaService } from "@/services/mfa.service";
import { useAuthStore } from "@/store/authStore";
import { useMfaStore } from "@/store/mfaStore";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

export const useMfaChallenge = () => {
  const navigate = useNavigate();
  const setAccessToken = useAuthStore((s) => s.setAccessToken);
  const mfaSessionToken = useMfaStore((s) => s.mfaSessionToken);
  const isMfaSessionValid = useMfaStore((s) => s.isMfaSessionValid);
  const clearMfaSession = useMfaStore((s) => s.clearMfaSession);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submitCode = async (code: string) => {
    if (!mfaSessionToken || !isMfaSessionValid()) {
      clearMfaSession();
      navigate("/login");
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const data = await mfaService.challenge({
        mfa_session_token: mfaSessionToken,
        code,
      });
      clearMfaSession();
      setAccessToken(data.access_token);
      navigate("/");
    } catch (err) {
      const status = getApiStatus(err);
      if (status === 400) {
        setError("Invalid code. Please try again.");
      } else if (status === 401) {
        setError("Session expired. Please login again.");
        clearMfaSession();
        setTimeout(() => navigate("/login"), 2000);
      } else if (status === 429) {
        setError("Too many attempts. Please wait and try again.");
      } else {
        setError(getApiError(err, "Verification failed."));
      }
    } finally {
      setIsLoading(false);
    }
  };

  return { submitCode, isLoading, error };
};
