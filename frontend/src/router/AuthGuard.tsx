import { Navigate, Outlet } from "react-router-dom";
import { authService } from "../services/auth.service";

export const AuthGuard = () => {
  const isAuthenticated = !!authService.getToken();
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />;
};
