import { Component, type ErrorInfo, type ReactNode } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";

interface ErrorBoundaryProps {
  children: ReactNode;
  /** Optional label describing which part of the UI this boundary protects. */
  scope?: string;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // In production this would report to an error-tracking service.
    console.error(`[ErrorBoundary${this.props.scope ? `:${this.props.scope}` : ""}]`, error, info);
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null });
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-[320px] w-full flex-col items-center justify-center gap-3 rounded-lg border border-border bg-card p-8 text-center">
          <div className="flex h-11 w-11 items-center justify-center rounded-full bg-destructive/10">
            <AlertTriangle className="h-5 w-5 text-destructive" />
          </div>
          <div className="space-y-1">
            <h3 className="text-sm font-semibold">Something broke on this screen</h3>
            <p className="max-w-sm text-sm text-muted-foreground">
              {this.props.scope ? `The ${this.props.scope} ` : "This section "}
              ran into a problem rendering. You can try again, or reload the page if it keeps happening.
            </p>
          </div>
          <Button size="sm" variant="outline" onClick={this.handleReset}>
            <RefreshCw />
            Try again
          </Button>
        </div>
      );
    }

    return this.props.children;
  }
}
