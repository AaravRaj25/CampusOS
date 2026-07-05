import { CalendarClock, MapPin } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Separator } from "@/components/ui/separator";
import type { UpcomingEvent } from "@/types/dashboard";

export function UpcomingEvents({ events }: { events: UpcomingEvent[] }) {
  return (
    <Card className="flex h-full flex-col">
      <CardHeader>
        <CardTitle className="text-sm font-semibold">Upcoming</CardTitle>
      </CardHeader>
      <CardContent className="flex-1 pt-0">
        {events.length === 0 ? (
          <EmptyState />
        ) : (
          <ul className="flex flex-col">
            {events.map((event, index) => (
              <li key={event.id}>
                <div className="flex gap-3 py-3">
                  <div className="flex h-9 w-9 shrink-0 flex-col items-center justify-center rounded-md bg-primary/10 text-primary">
                    <span className="text-[10px] font-medium uppercase leading-none">
                      {new Date(event.starts_at).toLocaleDateString(undefined, { month: "short" })}
                    </span>
                    <span className="text-sm font-semibold leading-none">
                      {new Date(event.starts_at).getDate()}
                    </span>
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium leading-snug">{event.title}</p>
                    <div className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <CalendarClock className="h-3 w-3" />
                        {new Date(event.starts_at).toLocaleTimeString(undefined, {
                          hour: "numeric",
                          minute: "2-digit",
                        })}
                      </span>
                      {event.location && (
                        <span className="flex items-center gap-1">
                          <MapPin className="h-3 w-3" />
                          {event.location}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                {index < events.length - 1 && <Separator />}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-10 text-center">
      <CalendarClock className="h-8 w-8 text-muted-foreground/50" />
      <p className="text-sm text-muted-foreground">Nothing scheduled right now.</p>
    </div>
  );
}

export function UpcomingEventsSkeleton() {
  return (
    <Card className="flex h-full flex-col">
      <CardHeader>
        <Skeleton className="h-4 w-20" />
      </CardHeader>
      <CardContent className="flex flex-col gap-4 pt-0">
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="flex gap-3">
            <Skeleton className="h-9 w-9 shrink-0 rounded-md" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-3.5 w-2/3" />
              <Skeleton className="h-3 w-1/3" />
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
