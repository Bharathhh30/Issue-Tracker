import { Button } from "@/components/ui/button";
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { useForgotPassword } from "@/hooks/useForgotPassword";
import { type ForgotPasswordFormValues, forgotPasswordSchema } from "@/lib/validations/auth";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";

const ForgotPasswordForm = () => {
  const { forgotPassword, isLoading, error, isSuccess } = useForgotPassword();

  const form = useForm<ForgotPasswordFormValues>({
    resolver: zodResolver(forgotPasswordSchema),
    defaultValues: {
      email: "",
    },
    mode: "onTouched",
  });

  const onSubmit = async (values: ForgotPasswordFormValues) => {
    await forgotPassword({ email: values.email.toLowerCase() });
  };

  if (isSuccess) {
    return (
      <div className="text-center py-4">
        <h3 className="text-lg font-bold text-white mb-2">Check your email</h3>
        <p className="text-sm text-zinc-400 mb-6">
          We've sent a password reset link to your email address.
        </p>
        <Link to="/login" className="text-sm text-amber-500 hover:underline">
          Back to Login
        </Link>
      </div>
    );
  }

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        {error && (
          <div className="p-3 rounded-md bg-destructive/10 border border-destructive/20 text-center">
            <p className="text-sm text-destructive font-medium">{error}</p>
          </div>
        )}

        <FormField
          control={form.control}
          name="email"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Email</FormLabel>
              <FormControl>
                <Input
                  {...field}
                  type="email"
                  placeholder="you@example.com"
                  disabled={isLoading}
                  className="bg-zinc-900 border-zinc-800 text-white"
                />
              </FormControl>
              <FormMessage />
            </FormItem>
          )}
        />

        <Button
          type="submit"
          disabled={isLoading}
          className="w-full bg-amber-600 hover:bg-amber-500 text-white font-bold"
        >
          {isLoading ? "Sending..." : "Send Reset Link"}
        </Button>

        <div className="text-center">
          <Link to="/login" className="text-sm text-zinc-500 hover:text-white">
            Back to Login
          </Link>
        </div>
      </form>
    </Form>
  );
};

export default ForgotPasswordForm;
