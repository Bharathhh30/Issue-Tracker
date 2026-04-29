import AuthLayout from "@/components/auth/AuthLayout";
import RegisterForm from "@/components/auth/RegisterForm";

const RegisterPage = () => {
  return (
    <AuthLayout
      title="Create an account"
      subtitle="Get started with your project management journey"
    >
      <RegisterForm />
    </AuthLayout>
  );
};

export default RegisterPage;
