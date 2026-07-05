import { Navigate, Outlet, useLocation } from "react-router-dom";
import { PageLoader } from "./PageLoader";
import { useAuth } from "@/hooks/useAuth";
import { ROUTES } from "@/lib/constants";

/**
 * Guards nested routes behind authentication. While the session is being
 * hydrated (e.g. on a hard refresh), a full-page loader is shown so we never
 * flash the login screen for an already-authenticated user.
 */
export function ProtectedRoute() {
  const { isAuthenticated, isInitializing } = useAuth();
  const location = useLocation();

  if (isInitializing) return <PageLoader />;

  if (!isAuthenticated) {
    return <Navigate to={ROUTES.login} state={{ from: location }} replace />;
  }

  return <Outlet />;
}

/**
 * Guards auth routes (login/register) from being visited while already
 * signed in — sends the user straight to the dashboard instead.
 */
export function PublicOnlyRoute() {
  const { isAuthenticated, isInitializing } = useAuth();

  if (isInitializing) return <PageLoader />;

  if (isAuthenticated) {
    return <Navigate to={ROUTES.dashboard} replace />;
  }

  return <Outlet />;
}
