import { AlertCircle, RefreshCw } from "lucide-react";
import { useDashboardOverview } from "@/hooks/useDashboardOverview";
import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { StatCardGrid, StatCardGridSkeleton } from "@/components/dashboard/StatCardGrid";
import { ActivityFeed, ActivityFeedSkeleton } from "@/components/dashboard/ActivityFeed";
import { UpcomingEvents, UpcomingEventsSkeleton } from "@/components/dashboard/UpcomingEvents";
import { normalizeError } from "@/lib/axios";

export function DashboardPage() {
  const { user } = useAuth();
  const { data, isPending, isError, error, refetch, isFetching } = useDashboardOverview();

  const firstName = user?.full_name.split(" ")[0] ?? "there";

  if (isError) {
    const normalized = normalizeError(error);
    return (
      <div className="flex flex-col items-center justify-center gap-3 rounded-lg border border-border bg-card py-16 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-full bg-destructive/10">
          <AlertCircle className="h-5 w-5 text-destructive" />
        </div>
        <div className="space-y-1">
          <h3 className="text-sm font-semibold">Couldn't load your dashboard</h3>
          <p className="max-w-sm text-sm text-muted-foreground">{normalized.message}</p>
        </div>
        <Button size="sm" variant="outline" onClick={() => refetch()} isLoading={isFetching}>
          <RefreshCw />
          Retry
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h2 className="text-lg font-semibold tracking-tight">Welcome back, {firstName}</h2>
        <p className="text-sm text-muted-foreground">
          Here's what's happening across your courses today.
        </p>
      </div>

      {isPending ? <StatCardGridSkeleton /> : <StatCardGrid stats={data.stats} />}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2">
          {isPending ? <ActivityFeedSkeleton /> : <ActivityFeed items={data.recent_activity} />}
        </div>
        <div>
          {isPending ? <UpcomingEventsSkeleton /> : <UpcomingEvents events={data.upcoming_events} />}
        </div>
      </div>
    </div>
  );
}
