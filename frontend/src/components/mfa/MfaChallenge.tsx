import { useMfaChallenge } from "@/hooks/useMfaChallenge";
import { useMfaStore } from "@/store/mfaStore";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

const inputClasses =
  "h-12 w-full rounded-md border border-zinc-800 bg-zinc-900 px-3 text-lg text-white placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-amber-500 tracking-[0.5em] text-center font-mono";

const MfaChallenge = () => {
  const navigate = useNavigate();
  const isMfaSessionValid = useMfaStore((s) => s.isMfaSessionValid);
  const clearMfaSession = useMfaStore((s) => s.clearMfaSession);
  const { submitCode, isLoading, error } = useMfaChallenge();
  const [code, setCode] = useState("");

  useEffect(() => {
    if (!isMfaSessionValid()) {
      clearMfaSession();
      navigate("/login");
    }
  }, [isMfaSessionValid, clearMfaSession, navigate]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (code.length === 6) {
      submitCode(code);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="text-center space-y-2">
        <div className="h-12 w-12 rounded-full bg-amber-500/20 flex items-center justify-center mx-auto">
          <span className="text-amber-400 text-xl">🔐</span>
        </div>
        <p className="text-sm text-zinc-400">
          Enter the 6-digit code from your authenticator app to complete sign in.
        </p>
      </div>

      {error && <p className="text-sm text-red-500 text-center">{error}</p>}

      <div className="space-y-1">
        <label
          htmlFor="mfa-code"
          className="text-xs font-medium text-zinc-400 uppercase tracking-wider"
        >
          Verification Code
        </label>
        <input
          id="mfa-code"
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

      <button
        type="submit"
        disabled={isLoading || code.length !== 6}
        className="h-10 w-full rounded-md bg-amber-600 text-sm font-bold text-white hover:bg-amber-500 disabled:opacity-50"
      >
        {isLoading ? "Verifying..." : "Verify"}
      </button>

      <p className="text-center text-sm text-zinc-500">
        Lost access?{" "}
        <button
          type="button"
          onClick={() => {
            clearMfaSession();
            navigate("/login");
          }}
          className="text-amber-500 hover:underline"
        >
          Return to login
        </button>
      </p>
    </form>
  );
};

export default MfaChallenge;
