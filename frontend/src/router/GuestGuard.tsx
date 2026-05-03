import { useAuth } from "@/hooks/useAuth";
import { Navigate, Outlet } from "react-router-dom";

/**
 * Prevents authenticated users from accessing public auth pages
 * (Login, Register, etc.). Redirects them to the home page.
 */
const GuestGuard = () => {
  const { isAuthenticated } = useAuth();

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
};

export default GuestGuard;
