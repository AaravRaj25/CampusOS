import {
  LayoutDashboard,
  BookOpen,
  CalendarDays,
  MessagesSquare,
  Settings,
  GraduationCap,
} from "lucide-react";
import type { ComponentType } from "react";
import { NavLink } from "react-router-dom";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { ROUTES } from "@/lib/constants";

interface NavItem {
  label: string;
  to?: string;
  icon: ComponentType<{ className?: string }>;
  comingSoon?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", to: ROUTES.dashboard, icon: LayoutDashboard },
  { label: "Courses", icon: BookOpen, comingSoon: true },
  { label: "Calendar", icon: CalendarDays, comingSoon: true },
  { label: "Messages", icon: MessagesSquare, comingSoon: true },
];

export function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="flex flex-1 flex-col gap-6 overflow-y-auto px-3 py-4">
      <div className="flex flex-col gap-0.5">
        <p className="px-2 pb-1.5 text-xs font-medium uppercase tracking-wider text-muted-foreground/70">
          Workspace
        </p>
        {NAV_ITEMS.map((item) => (
          <SidebarLink key={item.label} item={item} onNavigate={onNavigate} />
        ))}
      </div>
    </nav>
  );
}

function SidebarLink({ item, onNavigate }: { item: NavItem; onNavigate?: () => void }) {
  const Icon = item.icon;

  if (item.comingSoon || !item.to) {
    return (
      <div
        className="flex cursor-not-allowed items-center gap-2.5 rounded-md px-2 py-1.5 text-sm text-muted-foreground/50"
        title="Coming soon"
      >
        <Icon className="h-4 w-4 shrink-0" />
        <span className="flex-1 truncate">{item.label}</span>
        <Badge variant="outline" className="px-1.5 py-0 text-[10px] font-normal text-muted-foreground/60">
          Soon
        </Badge>
      </div>
    );
  }

  return (
    <NavLink
      to={item.to}
      onClick={onNavigate}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-2.5 rounded-md px-2 py-1.5 text-sm font-medium transition-colors",
          isActive
            ? "bg-sidebar-accent text-foreground"
            : "text-sidebar-foreground hover:bg-sidebar-accent/70 hover:text-foreground",
        )
      }
    >
      <Icon className="h-4 w-4 shrink-0" />
      <span className="flex-1 truncate">{item.label}</span>
    </NavLink>
  );
}

export function SidebarBrand() {
  return (
    <div className="flex h-14 items-center gap-2 px-4">
      <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
        <GraduationCap className="h-4 w-4" />
      </div>
      <span className="text-sm font-semibold tracking-tight">CampusOS</span>
    </div>
  );
}

export function SidebarFooterLink() {
  return (
    <div className="border-t border-sidebar-border p-3">
      <div
        className="flex cursor-not-allowed items-center gap-2.5 rounded-md px-2 py-1.5 text-sm text-muted-foreground/50"
        title="Coming soon"
      >
        <Settings className="h-4 w-4 shrink-0" />
        <span className="flex-1 truncate">Settings</span>
        <Badge variant="outline" className="px-1.5 py-0 text-[10px] font-normal text-muted-foreground/60">
          Soon
        </Badge>
      </div>
    </div>
  );
}
