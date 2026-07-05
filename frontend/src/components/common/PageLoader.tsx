import { LoadingSpinner } from "./LoadingSpinner";

/** Full-viewport loading state used while the app or a route is bootstrapping. */
export function PageLoader() {
  return (
    <div className="flex h-screen w-full flex-col items-center justify-center gap-3 bg-background">
      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold">
        C
      </div>
      <LoadingSpinner size={18} />
    </div>
  );
}
