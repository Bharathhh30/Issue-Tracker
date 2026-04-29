import AuthLayout from "@/components/auth/AuthLayout";
import LoginForm from "@/components/auth/LoginForm";

const LoginPage = () => {
  return (
    <AuthLayout title="Sign in" subtitle="Enter your credentials to access your account">
      <LoginForm />
    </AuthLayout>
  );
};

export default LoginPage;
