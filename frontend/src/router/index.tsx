import AppLayout from "@/components/layout/AppLayout";
import FullPageLayout from "@/components/layout/FullPageLayout";
import DashboardPage from "@/pages/DashboardPage";
import IssuesPage from "@/pages/IssuesPage";
import SettingsPage from "@/pages/SettingsPage";
import ForgotPasswordPage from "@/pages/auth/ForgotPasswordPage";
import LoginPage from "@/pages/auth/LoginPage";
import MfaChallengePage from "@/pages/auth/MfaChallengePage";
import RegisterPage from "@/pages/auth/RegisterPage";
import ResetPasswordPage from "@/pages/auth/ResetPasswordPage";
import ProfilePage from "@/pages/profile/ProfilePage";
import HomePage from "@/pages/projects/HomePage";
import IssueDetailPage from "@/pages/projects/IssueDetailPage";
import ProjectDetailPage from "@/pages/projects/ProjectDetailPage";
import SecuritySettingsPage from "@/pages/settings/SecuritySettingsPage";
import { createBrowserRouter } from "react-router-dom";
import AuthGuard from "./AuthGuard";
import GuestGuard from "./GuestGuard";

export const router = createBrowserRouter([
  // ── Protected routes ──
  {
    path: "/",
    element: <AuthGuard />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { index: true, element: <HomePage /> },
          { path: "dashboard", element: <DashboardPage /> },
          { path: "issues", element: <IssuesPage /> },
          { path: "settings", element: <SettingsPage /> },
          { path: "projects/:projectId", element: <ProjectDetailPage /> },
          { path: "projects/:projectId/issues/:issueId", element: <IssueDetailPage /> },
          { path: "settings/security", element: <SecuritySettingsPage /> },
        ],
      },
      {
        element: <FullPageLayout />,
        children: [{ path: "profile", element: <ProfilePage /> }],
      },
    ],
  },

  // ── Public routes (auth) ──
  {
    element: <GuestGuard />,
    children: [
      { path: "/login", element: <LoginPage /> },
      { path: "/register", element: <RegisterPage /> },
      { path: "/forgot-password", element: <ForgotPasswordPage /> },
      { path: "/reset-password", element: <ResetPasswordPage /> },
      { path: "/mfa-challenge", element: <MfaChallengePage /> },
    ],
  },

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
