import type { ComponentType } from "react";
import {
  CheckCircle2,
  FileText,
  Megaphone,
  CalendarPlus,
  BookMarked,
  Inbox,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Skeleton } from "@/components/ui/skeleton";
import { getInitials, formatRelativeTime } from "@/lib/utils";
import type { ActivityItem, ActivityType } from "@/types/dashboard";

const ACTIVITY_ICONS: Record<ActivityType, ComponentType<{ className?: string }>> = {
  assignment_submitted: FileText,
  grade_posted: CheckCircle2,
  course_enrolled: BookMarked,
  announcement: Megaphone,
  event_scheduled: CalendarPlus,
};

export function ActivityFeed({ items }: { items: ActivityItem[] }) {
  return (
    <Card className="flex h-full flex-col">
      <CardHeader>
        <CardTitle className="text-sm font-semibold">Recent activity</CardTitle>
      </CardHeader>
      <CardContent className="flex-1 pt-0">
        {items.length === 0 ? (
          <EmptyState />
        ) : (
          <ul className="flex flex-col gap-4">
            {items.map((item) => {
              const Icon = ACTIVITY_ICONS[item.type];
              return (
                <li key={item.id} className="flex gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-secondary">
                    <Icon className="h-4 w-4 text-muted-foreground" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium leading-snug">{item.title}</p>
                    <p className="truncate text-xs text-muted-foreground">{item.description}</p>
                    <div className="mt-1 flex items-center gap-1.5">
                      <Avatar className="h-4 w-4">
                        <AvatarImage src={item.actor_avatar_url ?? undefined} alt={item.actor_name} />
                        <AvatarFallback className="text-[8px]">
                          {getInitials(item.actor_name)}
                        </AvatarFallback>
                      </Avatar>
                      <span className="text-xs text-muted-foreground">
                        {item.actor_name} · {formatRelativeTime(item.created_at)}
                      </span>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center gap-2 py-10 text-center">
      <Inbox className="h-8 w-8 text-muted-foreground/50" />
      <p className="text-sm text-muted-foreground">No activity yet. Check back soon.</p>
    </div>
  );
}

export function ActivityFeedSkeleton() {
  return (
    <Card className="flex h-full flex-col">
      <CardHeader>
        <Skeleton className="h-4 w-28" />
      </CardHeader>
      <CardContent className="flex flex-col gap-4 pt-0">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="flex gap-3">
            <Skeleton className="h-8 w-8 shrink-0 rounded-full" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-3.5 w-3/4" />
              <Skeleton className="h-3 w-1/2" />
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
