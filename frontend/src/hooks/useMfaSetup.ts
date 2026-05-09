import { getApiError, getApiStatus } from "@/lib/api-client";
import { mfaService } from "@/services/mfa.service";
import { useState } from "react";

type SetupStep = "idle" | "qr" | "verify" | "done";

export const useMfaSetup = () => {
  const [step, setStep] = useState<SetupStep>("idle");
  const [secret, setSecret] = useState("");
  const [otpauthUri, setOtpauthUri] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startSetup = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const data = await mfaService.setup();
      setSecret(data.secret);
      setOtpauthUri(data.otpauth_uri);
      setStep("qr");
    } catch (err) {
      const status = getApiStatus(err);
      if (status === 409) {
        setError("MFA is already enabled on your account.");
      } else {
        setError(getApiError(err, "Failed to start MFA setup."));
      }
    } finally {
      setIsLoading(false);
    }
  };

  const verifySetup = async (code: string) => {
    setIsLoading(true);
    setError(null);

    try {
      await mfaService.verifySetup({ code });
      setStep("done");
    } catch (err) {
      const status = getApiStatus(err);
      if (status === 400) {
        setError("Invalid code. Please try again.");
      } else if (status === 429) {
        setError("Too many attempts. Please wait 5 minutes.");
      } else if (status === 409) {
        setError("MFA is already enabled.");
        setStep("done");
      } else {
        setError(getApiError(err, "Verification failed."));
      }
    } finally {
      setIsLoading(false);
    }
  };

  const reset = () => {
    setStep("idle");
    setSecret("");
    setOtpauthUri("");
    setError(null);
  };

  return { step, secret, otpauthUri, isLoading, error, startSetup, verifySetup, reset };
};
