import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";
import { ApiError } from "./client";

/** Retry only what retrying can fix: the API unreachable, or a server error. Never a 4xx. */
function retry(failureCount: number, error: unknown): boolean {
  return (
    error instanceof ApiError && (error.status === 0 || error.status >= 500) && failureCount < 2
  );
}

/**
 * `onUnauthorized` runs when any request is refused with 401: the saved key was revoked or
 * belongs to another environment, so the app signs out and asks for a key again.
 */
export function makeQueryClient(onUnauthorized: () => void, options?: { retry: false }) {
  const onError = (error: unknown) => {
    if (error instanceof ApiError && error.status === 401) onUnauthorized();
  };
  return new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: { retry: options?.retry ?? retry, staleTime: 30_000, refetchOnWindowFocus: false },
      mutations: { retry: false },
    },
  });
}
