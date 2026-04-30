import AuthLayout from "@/components/auth/AuthLayout";
import MfaChallenge from "@/components/mfa/MfaChallenge";

const MfaChallengePage = () => {
  return (
    <AuthLayout title="Two-Factor Authentication" subtitle="Verify your identity to continue">
      <MfaChallenge />
    </AuthLayout>
  );
};

export default MfaChallengePage;
