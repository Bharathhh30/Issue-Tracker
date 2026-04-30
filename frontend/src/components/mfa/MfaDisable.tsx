import { useMfaDisable } from "@/hooks/useMfaDisable";
import { useState } from "react";

const inputClasses =
  "h-10 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 text-sm text-white placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-500";

const MfaDisable = ({ onComplete }: { onComplete?: () => void }) => {
  const { disableMfa, isLoading, error, isSuccess, reset } = useMfaDisable();
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [showForm, setShowForm] = useState(false);

  if (isSuccess) {
    return (
      <div className="space-y-4 text-center">
        <div className="h-12 w-12 rounded-full bg-green-500/20 flex items-center justify-center mx-auto">
          <span className="text-green-400 text-xl">✓</span>
        </div>
        <h3 className="text-lg font-bold text-white">MFA Disabled</h3>
        <p className="text-sm text-zinc-400">
          Two-factor authentication has been removed from your account.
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

  if (!showForm) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-zinc-400">
          Two-factor authentication is currently enabled. You can disable it below.
        </p>
        <button
          type="button"
          onClick={() => setShowForm(true)}
          className="h-10 w-full rounded-md bg-red-600 text-sm font-bold text-white hover:bg-red-500"
        >
          Disable Two-Factor Authentication
        </button>
      </div>
    );
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    disableMfa(password, code);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <p className="text-sm text-zinc-400">
        To disable MFA, enter your current password and a code from your authenticator app.
      </p>

      {error && <p className="text-sm text-red-500">{error}</p>}

      <div className="space-y-1">
        <label
          htmlFor="disable-password"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Password
        </label>
        <input
          id="disable-password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="Enter your password"
          className={inputClasses}
          disabled={isLoading}
        />
      </div>

      <div className="space-y-1">
        <label
          htmlFor="disable-code"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Authenticator Code
        </label>
        <input
          id="disable-code"
          type="text"
          inputMode="numeric"
          maxLength={6}
          value={code}
          onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
          placeholder="000000"
          className={`${inputClasses} tracking-[0.5em] text-center`}
          disabled={isLoading}
        />
      </div>

      <div className="flex gap-3">
        <button
          type="button"
          onClick={() => {
            setShowForm(false);
            reset();
          }}
          className="h-10 flex-1 rounded-md bg-zinc-800 text-sm font-bold text-white hover:bg-zinc-700"
        >
          Cancel
        </button>
        <button
          type="submit"
          disabled={isLoading || !password || code.length !== 6}
          className="h-10 flex-1 rounded-md bg-red-600 text-sm font-bold text-white hover:bg-red-500 disabled:opacity-50"
        >
          {isLoading ? "Disabling..." : "Disable MFA"}
        </button>
      </div>
    </form>
  );
};

export default MfaDisable;
