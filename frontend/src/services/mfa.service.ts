import { apiClient } from "@/lib/api-client";
import type { AuthResponse } from "@/types/auth";
import type {
  MfaChallengePayload,
  MfaDisablePayload,
  MfaSetupResponse,
  MfaVerifySetupPayload,
} from "@/types/mfa";

export const mfaService = {
  setup: async (): Promise<MfaSetupResponse> => {
    const { data } = await apiClient.post<MfaSetupResponse>("/api/v1/auth/mfa/setup");
    return data;
  },

  verifySetup: async (payload: MfaVerifySetupPayload): Promise<void> => {
    await apiClient.post("/api/v1/auth/mfa/verify-setup", payload);
  },

  challenge: async (payload: MfaChallengePayload): Promise<AuthResponse> => {
    const { data } = await apiClient.post<AuthResponse>("/api/v1/auth/mfa/challenge", payload);
    return data;
  },

  disable: async (payload: MfaDisablePayload): Promise<void> => {
    await apiClient.post("/api/v1/auth/mfa/disable", payload);
  },
};
