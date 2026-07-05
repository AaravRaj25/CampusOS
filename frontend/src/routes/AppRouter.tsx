import { createBrowserRouter, Navigate, RouterProvider } from "react-router-dom";
import { ProtectedRoute, PublicOnlyRoute } from "@/components/common/ProtectedRoute";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { ROUTES } from "@/lib/constants";

const router = createBrowserRouter([
  {
    element: <PublicOnlyRoute />,
    children: [
      { path: ROUTES.login, element: <LoginPage /> },
      { path: ROUTES.register, element: <RegisterPage /> },
    ],
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <DashboardLayout />,
        children: [
          {
            path: ROUTES.dashboard,
            element: <DashboardPage />,
            handle: { title: "Dashboard", description: "Your campus at a glance" },
          },
        ],
      },
    ],
  },
  { path: "/", element: <Navigate to={ROUTES.dashboard} replace /> },
  { path: "*", element: <NotFoundPage /> },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
