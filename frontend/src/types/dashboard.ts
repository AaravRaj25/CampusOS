export interface DashboardStat {
  id: string;
  label: string;
  value: number;
  delta: number;
  unit?: string;
}

export type ActivityType =
  | "assignment_submitted"
  | "grade_posted"
  | "course_enrolled"
  | "announcement"
  | "event_scheduled";

export interface ActivityItem {
  id: string;
  type: ActivityType;
  title: string;
  description: string;
  created_at: string;
  actor_name: string;
  actor_avatar_url: string | null;
}

export interface UpcomingEvent {
  id: string;
  title: string;
  course_code: string | null;
  starts_at: string;
  location: string | null;
}

export interface DashboardOverview {
  stats: DashboardStat[];
  recent_activity: ActivityItem[];
  upcoming_events: UpcomingEvent[];
}
