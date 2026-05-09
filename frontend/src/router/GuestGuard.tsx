import { useAuth } from "@/hooks/useAuth";
import { Navigate, Outlet } from "react-router-dom";

/**
 * Prevents authenticated users from accessing public auth pages
 * (Login, Register, etc.). Redirects them to the home page.
 *
 * Must wait for isInitialized before acting — otherwise the silent refresh
 * in useAuthInit hasn't resolved yet and isAuthenticated is always false
 * on cold load, causing a flash of the login page before redirect.
 */
const GuestGuard = () => {
  const { isAuthenticated, isInitialized } = useAuth();

  if (!isInitialized) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-zinc-950">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-amber-500 border-t-transparent" />
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
};

export default GuestGuard;
