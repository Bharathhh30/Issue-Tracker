import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useCurrentUser } from "@/hooks/useCurrentUser";
import { mfaService } from "@/services/mfa.service";
import type { MfaSetupResponse } from "@/types/mfa";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Loader2, Shield, ShieldOff } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

const SettingsPage = () => {
  const { data: user, isLoading } = useCurrentUser();
  const queryClient = useQueryClient();

  // Setup state
  const [setupData, setSetupData] = useState<MfaSetupResponse | null>(null);
  const [verifyCode, setVerifyCode] = useState("");

  // Disable state
  const [showDisableForm, setShowDisableForm] = useState(false);
  const [disablePassword, setDisablePassword] = useState("");
  const [disableCode, setDisableCode] = useState("");

  const setupMutation = useMutation({
    mutationFn: () => mfaService.setup(),
    onSuccess: (data) => setSetupData(data),
    onError: () => toast.error("Failed to initialize MFA setup"),
  });

  const verifyMutation = useMutation({
    mutationFn: () => mfaService.verifySetup({ code: verifyCode }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["current-user"] });
      toast.success("MFA enabled successfully");
      setSetupData(null);
      setVerifyCode("");
    },
    onError: () => toast.error("Invalid code. Please try again."),
  });

  const disableMutation = useMutation({
    mutationFn: () => mfaService.disable({ password: disablePassword, code: disableCode }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["current-user"] });
      toast.success("MFA disabled");
      setShowDisableForm(false);
      setDisablePassword("");
      setDisableCode("");
    },
    onError: () => toast.error("Failed to disable MFA. Check your password and code."),
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Loader2 className="size-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="max-w-lg mx-auto py-8 space-y-6">
      <h1 className="font-display text-3xl font-normal text-foreground">Settings</h1>

      {/* MFA Card */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Shield className="size-5 text-amber-500" />
              <CardTitle className="text-base">Two-Factor Authentication</CardTitle>
            </div>
            {user?.mfa_enabled ? (
              <Badge className="bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
                <CheckCircle2 className="size-3 mr-1" />
                Enabled
              </Badge>
            ) : (
              <Badge variant="outline" className="text-muted-foreground">
                Disabled
              </Badge>
            )}
          </div>
          <CardDescription>
            {user?.mfa_enabled
              ? "Your account is protected with two-factor authentication."
              : "Add an extra layer of security to your account using an authenticator app."}
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-4">
          {!user?.mfa_enabled && !setupData && (
            <Button
              onClick={() => setupMutation.mutate()}
              disabled={setupMutation.isPending}
              className="bg-amber-600 hover:bg-amber-700 text-white"
            >
              {setupMutation.isPending ? (
                <>
                  <Loader2 className="size-4 animate-spin mr-2" />
                  Setting up...
                </>
              ) : (
                "Enable MFA"
              )}
            </Button>
          )}

          {!user?.mfa_enabled && setupData && (
            <div className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Scan this QR code with your authenticator app (Google Authenticator, Authy, etc.)
              </p>
              <div className="flex justify-center">
                <img
                  src={`https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(setupData.otpauth_uri)}`}
                  alt="MFA QR Code"
                  className="rounded-lg border p-2 bg-white"
                  width={180}
                  height={180}
                />
              </div>
              <div className="space-y-1">
                <p className="text-xs text-muted-foreground">Or enter this secret manually:</p>
                <code className="block w-full text-xs font-mono bg-muted px-3 py-2 rounded border select-all break-all">
                  {setupData.secret}
                </code>
              </div>
              <div className="space-y-2">
                <Label htmlFor="verify-code">Enter the 6-digit code from your app</Label>
                <Input
                  id="verify-code"
                  placeholder="000000"
                  maxLength={6}
                  value={verifyCode}
                  onChange={(e) => setVerifyCode(e.target.value.replace(/\D/g, ""))}
                  className="font-mono tracking-widest text-center"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={() => verifyMutation.mutate()}
                  disabled={verifyCode.length !== 6 || verifyMutation.isPending}
                  className="bg-amber-600 hover:bg-amber-700 text-white"
                >
                  {verifyMutation.isPending ? (
                    <>
                      <Loader2 className="size-4 animate-spin mr-2" />
                      Verifying...
                    </>
                  ) : (
                    "Verify & Enable"
                  )}
                </Button>
                <Button variant="outline" onClick={() => setSetupData(null)}>
                  Cancel
                </Button>
              </div>
            </div>
          )}

          {user?.mfa_enabled && !showDisableForm && (
            <Button
              variant="outline"
              onClick={() => setShowDisableForm(true)}
              className="text-destructive border-destructive hover:bg-destructive hover:text-destructive-foreground"
            >
              <ShieldOff className="size-4 mr-2" />
              Disable MFA
            </Button>
          )}

          {user?.mfa_enabled && showDisableForm && (
            <div className="space-y-3 pt-2 border-t">
              <p className="text-sm text-muted-foreground">
                Enter your password and current OTP code to disable MFA.
              </p>
              <div className="space-y-2">
                <Label htmlFor="disable-password">Password</Label>
                <Input
                  id="disable-password"
                  type="password"
                  placeholder="Your password"
                  value={disablePassword}
                  onChange={(e) => setDisablePassword(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="disable-code">Authenticator Code</Label>
                <Input
                  id="disable-code"
                  placeholder="000000"
                  maxLength={6}
                  value={disableCode}
                  onChange={(e) => setDisableCode(e.target.value.replace(/\D/g, ""))}
                  className="font-mono tracking-widest text-center"
                />
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={() => disableMutation.mutate()}
                  disabled={
                    !disablePassword || disableCode.length !== 6 || disableMutation.isPending
                  }
                  variant="destructive"
                >
                  {disableMutation.isPending ? (
                    <>
                      <Loader2 className="size-4 animate-spin mr-2" />
                      Disabling...
                    </>
                  ) : (
                    "Confirm Disable"
                  )}
                </Button>
                <Button variant="outline" onClick={() => setShowDisableForm(false)}>
                  Cancel
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default SettingsPage;
