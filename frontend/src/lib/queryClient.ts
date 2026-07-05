import { QueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { normalizeError } from "./axios";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60 * 1000,
      gcTime: 5 * 60 * 1000,
      retry: (failureCount, error) => {
        const normalized = normalizeError(error);
        // Don't retry auth/permission/validation errors — only transient ones.
        if ([400, 401, 403, 404, 422].includes(normalized.status)) return false;
        return failureCount < 2;
      },
      refetchOnWindowFocus: false,
    },
    mutations: {
      onError: (error) => {
        const normalized = normalizeError(error);
        if (!normalized.fieldErrors) {
          toast.error(normalized.message);
        }
      },
    },
  },
});
