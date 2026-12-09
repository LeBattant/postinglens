import { fireEvent, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { MAX_POSTING_CHARS } from "../api/limits";
import { page, POSTING_ID, posting } from "../test/fixtures";
import { renderApp } from "../test/render";
import { API, problem, server } from "../test/server";

function postingPageHandlers(saved: typeof posting = posting) {
  return [
    http.get(`${API}/postings/${POSTING_ID}`, () => HttpResponse.json(saved)),
    http.get(`${API}/postings/${POSTING_ID}/extractions`, () => HttpResponse.json(page([]))),
  ];
}

describe("new posting form", () => {
  it("validates before sending anything", async () => {
    let calls = 0;
    server.use(
      http.post(`${API}/postings`, () => {
        calls += 1;
        return HttpResponse.json(posting, { status: 201 });
      }),
    );
    const { user } = renderApp("/postings");

    await user.click(await screen.findByRole("button", { name: "Save posting" }));
    expect(screen.getByText("Paste the posting's text.")).toBeInTheDocument();

    // Typing 50,001 characters key by key is slow; a change event sets them at once.
    fireEvent.change(screen.getByLabelText("Posting text"), {
      target: { value: "x".repeat(MAX_POSTING_CHARS + 1) },
    });
    await user.click(screen.getByRole("button", { name: "Save posting" }));
    expect(screen.getByText(/The text is too long/)).toBeInTheDocument();
    expect(calls).toBe(0);
  });

  it("saves pasted text and opens the posting", async () => {
    let body: unknown;
    server.use(
      http.post(`${API}/postings`, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(posting, { status: 201 });
      }),
      ...postingPageHandlers(),
    );
    const { user, router } = renderApp("/postings");

    await user.type(await screen.findByLabelText("Posting text"), "Backend engineer at Acme");
    await user.click(screen.getByRole("button", { name: "Save posting" }));

    expect(await screen.findByRole("heading", { name: "Pasted posting" })).toBeInTheDocument();
    expect(body).toEqual({ text: "Backend engineer at Acme" });
    expect(router.state.location.pathname).toBe(`/postings/${POSTING_ID}`);
  });

  it("sends the chosen file as the upload's form data and opens the posting", async () => {
    // Checked where our code hands the request to the client: under jsdom, Node's fetch cannot
    // send a jsdom File (it fails or sends "[object Blob]"), while a browser sends it as is.
    // The API's own tests cover what it does with the bytes.
    const uploaded = { ...posting, source: "upload" as const, original_filename: "posting.txt" };
    const post = vi.spyOn(api, "POST").mockResolvedValue({
      data: uploaded,
      response: new Response(null, { status: 201 }),
    });
    server.use(...postingPageHandlers(uploaded));
    const file = new File(["Backend engineer wanted"], "posting.txt", { type: "text/plain" });
    const { user } = renderApp("/postings");

    await user.click(await screen.findByLabelText("Upload a file"));
    await user.upload(screen.getByLabelText(/PDF or text file/), file);
    await user.click(screen.getByRole("button", { name: "Save posting" }));

    expect(await screen.findByRole("heading", { name: "posting.txt" })).toBeInTheDocument();
    const [path, init] = post.mock.calls[0] as unknown as [
      string,
      { body: unknown; bodySerializer: (body: unknown) => FormData },
    ];
    expect(path).toBe("/postings/upload");
    expect(init.bodySerializer(init.body).get("file")).toBe(file);
  });

  it("refuses a file type the API cannot read", async () => {
    const { user } = renderApp("/postings");

    await user.click(await screen.findByLabelText("Upload a file"));
    // Set directly: the picker's `accept` filter is only a hint, so the form's check must hold.
    fireEvent.change(screen.getByLabelText(/PDF or text file/), {
      target: { files: [new File(["x"], "posting.docx", { type: "application/msword" })] },
    });
    await user.click(screen.getByRole("button", { name: "Save posting" }));

    expect(screen.getByText("Only PDF and .txt files can be read.")).toBeInTheDocument();
  });

  it("shows the API's error and keeps the text", async () => {
    server.use(
      http.post(`${API}/postings`, () =>
        problem(429, "Too Many Requests", "Rate limit exceeded.", { "retry-after": "12" }),
      ),
    );
    const { user } = renderApp("/postings");

    await user.type(await screen.findByLabelText("Posting text"), "Some posting");
    await user.click(screen.getByRole("button", { name: "Save posting" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Too many requests. Try again in 12 s.",
    );
    expect(screen.getByLabelText("Posting text")).toHaveValue("Some posting");
  });
});
