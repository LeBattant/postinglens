import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { apiBaseUrl } from "../api/client";
import { me, page } from "./fixtures";

export const API = apiBaseUrl();

/** A problem+json error, as the API sends them (ADR-006). */
export function problem(
  status: number,
  title: string,
  detail?: string,
  headers?: Record<string, string>,
) {
  return HttpResponse.json(
    { type: "about:blank", title, status, detail: detail ?? null, request_id: "req-test" },
    { status, headers: { "content-type": "application/problem+json", ...headers } },
  );
}

/** What every signed-in page asks for; tests add or override the rest. */
export const defaultHandlers = [
  http.get(`${API}/me`, () => HttpResponse.json(me)),
  http.get(`${API}/postings`, () => HttpResponse.json(page([]))),
  http.get(`${API}/profiles`, () => HttpResponse.json(page([]))),
];

export const server = setupServer(...defaultHandlers);
