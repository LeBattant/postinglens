import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

export type Schemas = components["schemas"];
export type Problem = Schemas["Problem"];

const API_KEY_HEADER = "X-API-Key";

/**
 * Where requests go. In development `/api` on the page's own origin, which the Vite dev server
 * forwards to the API (vite.config.ts); in the AWS build the Function URL (VITE_API_URL).
 * Absolute either way: the tests run outside a browser, where a relative URL is an error.
 */
export function apiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_URL;
  return configured || `${window.location.origin}/api`;
}

let currentKey: string | null = null;

/** The key sent with every request; set by ApiKeyProvider. */
export function setApiKey(key: string | null): void {
  currentKey = key;
}

export const api = createClient<paths>({
  baseUrl: apiBaseUrl(),
  // Looked up on every call, not captured once: test mocks (MSW) replace fetch after import.
  fetch: (request) => globalThis.fetch(request),
});

api.use({
  onRequest({ request }) {
    // A request that names its own key (checking a new one at sign-in) keeps it.
    if (currentKey && !request.headers.has(API_KEY_HEADER)) {
      request.headers.set(API_KEY_HEADER, currentKey);
    }
    return request;
  },
});

export function withKey(key: string): { headers: Record<string, string> } {
  return { headers: { [API_KEY_HEADER]: key } };
}

/** Any failed call: `status` 0 means the API could not be reached at all. */
export class ApiError extends Error {
  readonly status: number;
  readonly problem: Problem | null;
  readonly retryAfterSeconds: number | null;

  constructor(status: number, problem: Problem | null, retryAfterSeconds: number | null) {
    super(problem?.detail ?? problem?.title ?? `Request failed (${status})`);
    this.name = "ApiError";
    this.status = status;
    this.problem = problem;
    this.retryAfterSeconds = retryAfterSeconds;
  }
}

function isProblem(value: unknown): value is Problem {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as { title?: unknown }).title === "string" &&
    typeof (value as { status?: unknown }).status === "number"
  );
}

interface FetchResult<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

/** The response body on success; an ApiError for anything else, network failures included. */
export async function unwrap<T>(request: Promise<FetchResult<T>>): Promise<T> {
  let result: FetchResult<T>;
  try {
    result = await request;
  } catch {
    throw new ApiError(0, null, null);
  }
  const { data, error, response } = result;
  if (response.ok && data !== undefined) {
    return data;
  }
  const retryAfter = Number(response.headers.get("retry-after"));
  throw new ApiError(
    response.status,
    isProblem(error) ? error : null,
    Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : null,
  );
}

/** What to tell the user, for any error a query or mutation can produce. */
export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return "Something went wrong.";
  }
  switch (error.status) {
    case 0:
      return "Could not reach the API. Check that it is running and try again.";
    case 401:
      return "The API key was not accepted.";
    case 429:
      return error.retryAfterSeconds
        ? `Too many requests. Try again in ${error.retryAfterSeconds} s.`
        : "Too many requests. Try again in a moment.";
    case 422: {
      const fields = error.problem?.errors?.map((e) => e.msg) ?? [];
      return fields.length > 0 ? fields.join(" ") : error.message;
    }
    default:
      if (error.status >= 500 && !error.problem?.detail) {
        return `The server failed (${error.status}). Try again in a moment.`;
      }
      return error.message;
  }
}
