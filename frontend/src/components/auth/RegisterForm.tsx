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
import { useRegister } from "@/hooks/useRegister";
import { type RegisterFormValues, registerSchema } from "@/lib/validations/auth";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation } from "react-router-dom";

const RegisterForm = () => {
  const { register: registerUser, isLoading, error, fieldErrors } = useRegister();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const location = useLocation();
  const redirectMessage = (location.state as { errorMessage?: string } | null)?.errorMessage;

  const form = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      username: "",
      full_name: "",
      email: "",
      password: "",
      confirmPassword: "",
    },
    mode: "onTouched",
  });

  const onSubmit = async (values: RegisterFormValues) => {
    await registerUser({
      email: values.email.trim().toLowerCase(),
      password: values.password,
      username: values.username.trim().toLowerCase(),
      display_name: values.full_name.trim(),
    });
  };

  return (
    <Form {...form}>
      <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
        {redirectMessage && (
          <div className="p-3 rounded-md bg-amber-500/10 border border-amber-500/30 text-center">
            <p className="text-sm text-amber-400 font-medium">{redirectMessage}</p>
          </div>
        )}
        {error && (
          <div className="p-3 rounded-md bg-destructive/10 border border-destructive/20 text-center">
            <p className="text-sm text-destructive font-medium">{error}</p>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FormField
            control={form.control}
            name="username"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Username</FormLabel>
                <FormControl>
                  <Input
                    {...field}
                    placeholder="e.g. john_doe"
                    disabled={isLoading}
                    className="bg-zinc-900 border-zinc-800 text-white"
                  />
                </FormControl>
                {(form.formState.errors.username || fieldErrors?.username) && (
                  <FormMessage>
                    {form.formState.errors.username?.message ?? fieldErrors?.username}
                  </FormMessage>
                )}
              </FormItem>
            )}
          />

          <FormField
            control={form.control}
            name="full_name"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Full Name</FormLabel>
                <FormControl>
                  <Input
                    {...field}
                    placeholder="John Doe"
                    disabled={isLoading}
                    className="bg-zinc-900 border-zinc-800 text-white"
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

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
              {(form.formState.errors.email || fieldErrors?.email) && (
                <FormMessage>
                  {form.formState.errors.email?.message ?? fieldErrors?.email}
                </FormMessage>
              )}
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="password"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Password</FormLabel>
              <FormControl>
                <div className="relative">
                  <Input
                    {...field}
                    type={showPassword ? "text" : "password"}
                    placeholder="At least 10 characters"
                    disabled={isLoading}
                    className="bg-zinc-900 border-zinc-800 text-white pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-200"
                    tabIndex={-1}
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </FormControl>
              {(form.formState.errors.password || fieldErrors?.password) && (
                <FormMessage>
                  {form.formState.errors.password?.message ?? fieldErrors?.password}
                </FormMessage>
              )}
            </FormItem>
          )}
        />

        <FormField
          control={form.control}
          name="confirmPassword"
          render={({ field }) => (
            <FormItem>
              <FormLabel>Confirm Password</FormLabel>
              <FormControl>
                <div className="relative">
                  <Input
                    {...field}
                    type={showConfirmPassword ? "text" : "password"}
                    placeholder="Re-enter password"
                    disabled={isLoading}
                    className="bg-zinc-900 border-zinc-800 text-white pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-zinc-200"
                    tabIndex={-1}
                  >
                    {showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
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
          {isLoading ? "Creating account..." : "Register"}
        </Button>

        <p className="text-center text-sm text-zinc-500">
          Already have an account?{" "}
          <Link to="/login" className="text-amber-500 hover:underline">
            Sign In
          </Link>
        </p>
      </form>
    </Form>
  );
};

export default RegisterForm;
