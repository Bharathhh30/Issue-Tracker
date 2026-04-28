import { Navigate, createBrowserRouter } from "react-router-dom";
import { ForgotPasswordPage } from "../pages/auth/ForgotPasswordPage";
import { LoginPage } from "../pages/auth/LoginPage";
import { RegisterPage } from "../pages/auth/RegisterPage";
import { ResetPasswordPage } from "../pages/auth/ResetPasswordPage"; // Add this
import { AuthGuard } from "./AuthGuard"; // Add this

export const router = createBrowserRouter([
  { path: "/", element: <Navigate to="/login" replace /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  { path: "/forgot-password", element: <ForgotPasswordPage /> },
  { path: "/reset-password", element: <ResetPasswordPage /> }, // Add this
  {
    element: <AuthGuard />, // Protect the dashboard
    children: [{ path: "/dashboard", element: <div>Welcome to Dashboard!</div> }],
  },
]);
