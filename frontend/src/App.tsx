import { useAuthInit } from "@/hooks/useAuthInit";
import { router } from "@/router";
import { useAuthStore } from "@/store/authStore";
import { RouterProvider } from "react-router-dom";
import { Toaster } from "sonner";

export const App = () => {
  useAuthInit();
  const isInitialized = useAuthStore((s) => s.isInitialized);

  if (!isInitialized) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-zinc-950">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-amber-500 border-t-transparent shadow-[0_0_15px_rgba(245,158,11,0.2)]" />
      </div>
    );
  }

  return (
    <>
      <RouterProvider router={router} future={{ v7_startTransition: true }} />
      <Toaster richColors position="top-right" closeButton theme="system" />
    </>
  );
};
