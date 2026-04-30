import { useMfaSetup } from "@/hooks/useMfaSetup";
import { useState } from "react";
import QRCode from "react-qr-code";

const inputClasses =
  "h-10 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 text-sm text-white placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-500 tracking-[0.5em] text-center";

const MfaSetup = ({ onComplete }: { onComplete?: () => void }) => {
  const { step, secret, otpauthUri, isLoading, error, startSetup, verifySetup, reset } =
    useMfaSetup();
  const [code, setCode] = useState("");

  if (step === "idle") {
    return (
      <div className="space-y-4">
        <p className="text-sm text-zinc-400">
          Add an extra layer of security to your account using a TOTP authenticator app like Google
          Authenticator or Authy.
        </p>
        {error && <p className="text-sm text-red-500">{error}</p>}
        <button
          type="button"
          onClick={startSetup}
          disabled={isLoading}
          className="h-10 w-full rounded-md bg-amber-600 text-sm font-bold text-white hover:bg-amber-500 disabled:opacity-50"
        >
          {isLoading ? "Setting up..." : "Enable Two-Factor Authentication"}
        </button>
      </div>
    );
  }

  if (step === "done") {
    return (
      <div className="space-y-4 text-center">
        <div className="h-12 w-12 rounded-full bg-green-500/20 flex items-center justify-center mx-auto">
          <span className="text-green-400 text-xl">✓</span>
        </div>
        <h3 className="text-lg font-bold text-white">MFA Enabled</h3>
        <p className="text-sm text-zinc-400">
          Your account is now protected with two-factor authentication.
        </p>
        {onComplete && (
          <button
            type="button"
            onClick={onComplete}
            className="h-10 w-full rounded-md bg-zinc-800 text-sm font-bold text-white hover:bg-zinc-700"
          >
            Done
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <h3 className="text-sm font-medium text-white">1. Scan this QR code</h3>
        <p className="text-xs text-zinc-400">
          Open your authenticator app and scan the QR code below.
        </p>
        <div className="flex justify-center p-4 bg-white rounded-lg">
          <QRCode value={otpauthUri} size={180} />
        </div>
      </div>

      <div className="space-y-2">
        <h3 className="text-sm font-medium text-white">2. Save your backup code</h3>
        <p className="text-xs text-zinc-400">
          If you lose access to your authenticator app, use this code to recover. It will not be
          shown again.
        </p>
        <div className="bg-zinc-900 border border-zinc-800 rounded-md p-3 text-center">
          <code className="text-sm text-amber-400 font-mono select-all">{secret}</code>
        </div>
      </div>

      <div className="space-y-2">
        <h3 className="text-sm font-medium text-white">3. Enter verification code</h3>
        <p className="text-xs text-zinc-400">
          Enter the 6-digit code from your authenticator app to confirm setup.
        </p>
        {error && <p className="text-xs text-red-500">{error}</p>}
        <input
          type="text"
          inputMode="numeric"
          maxLength={6}
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
          placeholder="000000"
          className={inputClasses}
          disabled={isLoading}
        />
      </div>

      <div className="flex gap-3">
        <button
          type="button"
          onClick={reset}
          className="h-10 flex-1 rounded-md bg-zinc-800 text-sm font-bold text-white hover:bg-zinc-700"
        >
          Cancel
        </button>
        <button
          type="button"
          onClick={() => verifySetup(code)}
          disabled={isLoading || code.length !== 6}
          className="h-10 flex-1 rounded-md bg-amber-600 text-sm font-bold text-white hover:bg-amber-500 disabled:opacity-50"
        >
          {isLoading ? "Verifying..." : "Verify & Enable"}
        </button>
      </div>
    </div>
  );
};

export default MfaSetup;
