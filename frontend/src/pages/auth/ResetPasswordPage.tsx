import type React from "react";
import { AuthLayout } from "../../components/auth/AuthLayout";
import { ResetPasswordForm } from "../../components/auth/ResetPasswordForm";

export const ResetPasswordPage: React.FC = () => {
  return (
    <AuthLayout title="New Password">
      <ResetPasswordForm />
    </AuthLayout>
  );
};
