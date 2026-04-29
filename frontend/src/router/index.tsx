import ForgotPasswordPage from "@/pages/auth/ForgotPasswordPage";
import LoginPage from "@/pages/auth/LoginPage";
import RegisterPage from "@/pages/auth/RegisterPage";
import ResetPasswordPage from "@/pages/auth/ResetPasswordPage";
import AuthGuard from "@/router/AuthGuard";
import { authService } from "@/services/auth.service";
import { useAuthStore } from "@/store/authStore";
import { createBrowserRouter } from "react-router-dom";

export const router = createBrowserRouter([
  // ── Protected routes ──
  {
    path: "/",
    element: <AuthGuard />,
    children: [
      {
        index: true,
        element: (
          <div className="flex min-h-screen items-center justify-center bg-zinc-50 dark:bg-zinc-950">
            <div className="text-center space-y-4">
              <h1 className="text-2xl font-display font-bold text-zinc-900 dark:text-white">
                Dashboard
              </h1>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                Coming soon. You are logged in!
              </p>
              <button
                type="button"
                onClick={() => {
                  useAuthStore.getState().clearAuth();
                  authService.logout();
                }}
                className="text-sm font-bold text-amber-600 hover:text-amber-500 transition-colors"
              >
                Sign out
              </button>
            </div>
          </div>
        ),
      },
    ],
  },

  // ── Public routes (auth) ──
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  { path: "/forgot-password", element: <ForgotPasswordPage /> },
  { path: "/reset-password", element: <ResetPasswordPage /> },

  // ── 404 ──
  {
    path: "*",
    element: (
      <div className="flex min-h-screen items-center justify-center bg-zinc-50 dark:bg-zinc-950">
        <div className="text-center space-y-2">
          <h1 className="text-4xl font-bold text-zinc-900 dark:text-white">404</h1>
          <p className="text-sm text-zinc-500">Page not found.</p>
        </div>
      </div>
    ),
  },
]);
