import { getApiError, getApiStatus } from "@/lib/api-client";
import { authService } from "@/services/auth.service";
import { useAuthStore } from "@/store/authStore";
import { useMfaStore } from "@/store/mfaStore";
import type { LoginPayload } from "@/types/auth";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

type LoginFieldErrors = Partial<Record<"email" | "password", string>>;

export const useLogin = () => {
  const navigate = useNavigate();
  const setAccessToken = useAuthStore((s) => s.setAccessToken);
  const setMfaSession = useMfaStore((s) => s.setMfaSession);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<LoginFieldErrors>({});

  const login = async (payload: LoginPayload): Promise<void> => {
    setIsLoading(true);
    setError(null);
    setFieldErrors({});

    try {
      const response = await authService.loginRaw(payload);

      if (response.status === 202) {
        const mfaData = response.data;
        setMfaSession(mfaData.mfa_session_token, mfaData.expires_in);
        navigate("/mfa-challenge");
        return;
      }

      setAccessToken(response.data.access_token);

      const user = await authService.getMe();
      if (!user.mfa_enabled) {
        navigate("/settings/security");
      } else {
        navigate("/");
      }
    } catch (err) {
      const status = getApiStatus(err);
      const message = getApiError(err, "Login failed. Please try again.");
      if (status === 404) {
        // Email not registered — redirect to register with a pre-filled notice
        navigate("/register", {
          state: { errorMessage: "This email is not registered. Please sign up to continue." },
        });
      } else if (status === 401 || status === 422) {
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
