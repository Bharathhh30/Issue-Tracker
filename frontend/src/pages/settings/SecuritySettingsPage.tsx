import MfaDisable from "@/components/mfa/MfaDisable";
import MfaSetup from "@/components/mfa/MfaSetup";
import { useState } from "react";

const SecuritySettingsPage = () => {
  const [mfaEnabled, setMfaEnabled] = useState(false);

  return (
    <div className="text-zinc-900 dark:text-white">
      <div className="max-w-2xl mx-auto px-6 py-12">
        <h1 className="text-2xl font-bold mb-2">Security Settings</h1>
        <p className="text-sm text-zinc-500 dark:text-zinc-400 mb-8">
          Manage your account security preferences.
        </p>

        <div className="bg-zinc-50 dark:bg-zinc-900/40 border border-zinc-200 dark:border-zinc-800/50 rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">Two-Factor Authentication</h2>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                {mfaEnabled
                  ? "Your account is protected with MFA."
                  : "Add an extra layer of security to your account."}
              </p>
            </div>
            <span
              className={`text-xs font-bold px-2 py-1 rounded ${
                mfaEnabled
                  ? "bg-green-500/20 text-green-600 dark:text-green-400"
                  : "bg-zinc-100 dark:bg-zinc-800 text-zinc-500 dark:text-zinc-400"
              }`}
            >
              {mfaEnabled ? "Enabled" : "Disabled"}
            </span>
          </div>

          <div className="border-t border-zinc-200 dark:border-zinc-800 pt-4">
            {mfaEnabled ? (
              <MfaDisable onComplete={() => setMfaEnabled(false)} />
            ) : (
              <MfaSetup onComplete={() => setMfaEnabled(true)} />
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SecuritySettingsPage;
