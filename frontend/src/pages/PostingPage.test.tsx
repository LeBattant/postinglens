import { screen, within } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import {
  failed,
  match,
  page,
  POSTING_ID,
  posting,
  PROFILE_ID,
  profileSummary,
  succeeded,
} from "../test/fixtures";
import { renderApp } from "../test/render";
import { API, problem, server } from "../test/server";

const PATH = `/postings/${POSTING_ID}`;
const EXTRACTIONS = `${API}/postings/${POSTING_ID}/extractions`;
const MATCHES = `${API}/postings/${POSTING_ID}/matches`;

/** A response the test releases when it is ready, to look at the loading state in between. */
function gate() {
  let open = () => {};
  const opened = new Promise<void>((resolve) => {
    open = resolve;
  });
  return { open, opened };
}

function withPosting(extractions: (typeof succeeded)[]) {
  let stored = extractions;
  server.use(
    http.get(`${API}/postings/${POSTING_ID}`, () => HttpResponse.json(posting)),
    http.get(EXTRACTIONS, () => HttpResponse.json(page(stored))),
    http.get(MATCHES, () => HttpResponse.json(page([]))),
  );
  return {
    store: (next: (typeof succeeded)[]) => {
      stored = next;
    },
  };
}

describe("posting page: extraction", () => {
  it("offers an extraction when there is none", async () => {
    withPosting([]);
    renderApp(PATH);

    expect(await screen.findByText("No requirements extracted yet.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Extract requirements" })).toBeInTheDocument();
  });

  it("shows progress while extracting, then the extracted fields", async () => {
    const db = withPosting([]);
    const release = gate();
    server.use(
      http.post(EXTRACTIONS, async () => {
        await release.opened;
        db.store([succeeded]);
        return HttpResponse.json(succeeded, { status: 201 });
      }),
    );
    const { user } = renderApp(PATH);

    await user.click(await screen.findByRole("button", { name: "Extract requirements" }));

    expect(screen.getByText(/Extracting the requirements/)).toBeInTheDocument();
    release.open();

    const section = await screen.findByRole("region", { name: "Requirements" });
    expect(await within(section).findByText("Backend Engineer")).toBeInTheDocument();
    expect(within(section).getByText("Acme")).toBeInTheDocument();
    expect(within(section).getByText("Hybrid")).toBeInTheDocument();
    expect(within(section).getByText("3+ years")).toBeInTheDocument();
    expect(within(section).getByText("PostgreSQL")).toBeInTheDocument();
    // Fields the posting does not state say so, instead of showing nothing.
    expect(within(section).getAllByText("Not stated")).toHaveLength(2);
    expect(screen.queryByText(/Extracting the requirements/)).not.toBeInTheDocument();
  });

  it("shows a failed extraction with its reason and a retry", async () => {
    const db = withPosting([]);
    server.use(
      http.post(EXTRACTIONS, () => {
        db.store([failed]);
        return problem(502, "Bad Gateway", "The extraction failed.");
      }),
    );
    const { user } = renderApp(PATH);

    await user.click(await screen.findByRole("button", { name: "Extract requirements" }));

    expect(await screen.findByText(/The last extraction failed: The model's answer/)).toBeVisible();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("explains when the API cannot be reached", async () => {
    withPosting([]);
    server.use(http.post(EXTRACTIONS, () => HttpResponse.error()));
    const { user } = renderApp(PATH);

    await user.click(await screen.findByRole("button", { name: "Extract requirements" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the API");
  });

  it("shows a missing posting as an error", async () => {
    server.use(
      http.get(`${API}/postings/${POSTING_ID}`, () =>
        problem(404, "Not Found", "Posting not found."),
      ),
    );
    renderApp(PATH);

    expect(await screen.findByRole("alert")).toHaveTextContent("Posting not found.");
  });
});

describe("posting page: matching", () => {
  it("asks for a profile first when there is none", async () => {
    withPosting([succeeded]);
    renderApp(PATH);

    expect(await screen.findByText("No profile to match against yet.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Create a profile from a CV" })).toBeInTheDocument();
  });

  it("matches against the chosen profile and shows the result", async () => {
    withPosting([succeeded]);
    let matches: (typeof match)[] = [];
    let profileParam: string | null = null;
    server.use(
      http.get(`${API}/profiles`, () => HttpResponse.json(page([profileSummary]))),
      http.get(MATCHES, () => HttpResponse.json(page(matches))),
      http.post(MATCHES, ({ request }) => {
        profileParam = new URL(request.url).searchParams.get("profile_id");
        matches = [match];
        return HttpResponse.json(match, { status: 201 });
      }),
    );
    const { user } = renderApp(PATH);

    await user.click(await screen.findByRole("button", { name: "Match" }));

    const result = await screen.findByRole("article", { name: "Match with Backend CV" });
    expect(within(result).getByText("78")).toBeInTheDocument();
    expect(within(result).getByText(/every required skill is there/)).toBeInTheDocument();
    expect(within(result).getByRole("row", { name: /Location n\/a 5%/ })).toBeInTheDocument();
    expect(profileParam).toBe(PROFILE_ID);
  });
});
