import { useAuthInit } from "@/hooks/useAuthInit";
import { router } from "@/router";
import { RouterProvider } from "react-router-dom";

export const App = () => {
  useAuthInit();
  return <RouterProvider router={router} future={{ v7_startTransition: true }} />;
};
