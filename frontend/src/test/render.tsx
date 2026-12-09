import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter } from "react-router";
import { App } from "../App";
import { routes } from "../routes";

/** The whole app at `path`, signed in with a test key unless `key` is null. No retries. */
export function renderApp(path: string, { key = "test-key" }: { key?: string | null } = {}) {
  if (key !== null) window.sessionStorage.setItem("postinglens.apiKey", key);
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(<App router={router} retry={false} />);
  return { router, user: userEvent.setup() };
}
