import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { me, page, posting } from "../test/fixtures";
import { renderApp } from "../test/render";
import { API, problem, server } from "../test/server";

describe("signing in", () => {
  it("asks for a key, checks it with /me and keeps it for the session", async () => {
    const sent: (string | null)[] = [];
    server.use(
      http.get(`${API}/me`, ({ request }) => {
        sent.push(request.headers.get("x-api-key"));
        return HttpResponse.json(me);
      }),
    );
    const { user } = renderApp("/postings", { key: null });

    await user.type(screen.getByLabelText("API key"), "  pl_secret  ");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: "Your postings" })).toBeInTheDocument();
    expect(sent[0]).toBe("pl_secret");
    expect(window.sessionStorage.getItem("postinglens.apiKey")).toBe("pl_secret");
    expect(window.localStorage.getItem("postinglens.apiKey")).toBeNull();
  });

  it("keeps the key on the device only when asked to", async () => {
    const { user } = renderApp("/postings", { key: null });

    await user.type(screen.getByLabelText("API key"), "pl_secret");
    await user.click(screen.getByLabelText("Remember on this device"));
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await screen.findByRole("heading", { name: "Your postings" });
    expect(window.localStorage.getItem("postinglens.apiKey")).toBe("pl_secret");
  });

  it("validates an empty key without calling the API", async () => {
    const { user } = renderApp("/postings", { key: null });

    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(screen.getByText("Enter your API key.")).toBeInTheDocument();
    expect(screen.getByLabelText("API key")).toHaveAttribute("aria-invalid", "true");
  });

  it("says so when the key is refused", async () => {
    server.use(http.get(`${API}/me`, () => problem(401, "Unauthorized")));
    const { user } = renderApp("/postings", { key: null });

    await user.type(screen.getByLabelText("API key"), "wrong");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("This key was not accepted.")).toBeInTheDocument();
    expect(window.sessionStorage.getItem("postinglens.apiKey")).toBeNull();
  });

  it("signs out when a saved key stops working", async () => {
    server.use(
      http.get(`${API}/postings`, () => problem(401, "Unauthorized")),
      http.get(`${API}/me`, () => problem(401, "Unauthorized")),
    );
    renderApp("/postings");

    expect(await screen.findByText(/no longer accepted/)).toBeInTheDocument();
    expect(screen.getByLabelText("API key")).toBeInTheDocument();
  });

  it("shows the user's postings once signed in", async () => {
    server.use(
      http.get(`${API}/postings`, () =>
        HttpResponse.json(
          page([{ ...posting, preview: "Backend engineer at Acme", original_filename: null }]),
        ),
      ),
    );
    renderApp("/postings");

    expect(await screen.findByText("Backend engineer at Acme")).toBeInTheDocument();
    expect(await screen.findByText("Demo user")).toBeInTheDocument();
  });
});
