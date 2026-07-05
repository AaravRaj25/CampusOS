import { Outlet, useMatches } from "react-router-dom";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { ErrorBoundary } from "@/components/common/ErrorBoundary";

interface RouteHandle {
  title?: string;
  description?: string;
}

export function DashboardLayout() {
  const matches = useMatches();
  const current = matches[matches.length - 1];
  const handle = (current?.handle ?? {}) as RouteHandle;

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar title={handle.title ?? "CampusOS"} description={handle.description} />
        <main className="flex-1 overflow-y-auto">
          <div className="container animate-fade-in py-6 md:py-8">
            <ErrorBoundary scope="page">
              <Outlet />
            </ErrorBoundary>
          </div>
        </main>
      </div>
    </div>
  );
}
