import type { ReactNode } from "react";
import { GraduationCap } from "lucide-react";

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <div className="flex min-h-screen w-full bg-background">
      {/* Branding panel */}
      <div className="relative hidden w-1/2 flex-col justify-between overflow-hidden bg-zinc-950 p-10 text-zinc-50 lg:flex">
        <div
          className="pointer-events-none absolute inset-0 opacity-40"
          style={{
            backgroundImage:
              "radial-gradient(circle at 20% 20%, hsl(243 75% 59% / 0.35), transparent 45%), radial-gradient(circle at 80% 70%, hsl(243 75% 59% / 0.2), transparent 40%)",
          }}
        />
        <div className="relative flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-white/10">
            <GraduationCap className="h-4.5 w-4.5" />
          </div>
          <span className="text-sm font-semibold tracking-tight">CampusOS</span>
        </div>
        <div className="relative max-w-md space-y-3">
          <p className="text-2xl font-semibold leading-snug tracking-tight">
            Everything about your campus, organized in one place.
          </p>
          <p className="text-sm text-zinc-400">
            Courses, grades, and schedules — built for how students and faculty
            actually work.
          </p>
        </div>
        <p className="relative text-xs text-zinc-500">
          © {new Date().getFullYear()} CampusOS. All rights reserved.
        </p>
      </div>

      {/* Form panel */}
      <div className="flex w-full flex-col items-center justify-center px-6 py-12 lg:w-1/2">
        <div className="w-full max-w-sm">
          <div className="mb-8 flex flex-col gap-1 lg:hidden">
            <div className="mb-4 flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
                <GraduationCap className="h-4 w-4" />
              </div>
              <span className="text-sm font-semibold tracking-tight">CampusOS</span>
            </div>
          </div>

          <div className="mb-6 flex flex-col gap-1">
            <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
            <p className="text-sm text-muted-foreground">{subtitle}</p>
          </div>

          {children}

          <div className="mt-6 text-center text-sm text-muted-foreground">{footer}</div>
        </div>
      </div>
    </div>
  );
}
