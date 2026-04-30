import { useAuthInit } from "@/hooks/useAuthInit";
import { router } from "@/router";
import { RouterProvider } from "react-router-dom";
import { Toaster } from "sonner";

export const App = () => {
  useAuthInit();
  return (
    <>
      <RouterProvider router={router} future={{ v7_startTransition: true }} />
      <Toaster richColors position="top-right" closeButton theme="system" />
    </>
  );
};
