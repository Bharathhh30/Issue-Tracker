import AuthLayout from "@/components/auth/AuthLayout";
import ResetPasswordForm from "@/components/auth/ResetPasswordForm";

const ResetPasswordPage = () => {
  return (
    <AuthLayout title="Reset password" subtitle="Enter your new password below">
      <ResetPasswordForm />
    </AuthLayout>
  );
};

export default ResetPasswordPage;
