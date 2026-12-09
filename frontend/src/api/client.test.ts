import { describe, expect, it } from "vitest";
import spec from "../../openapi.json";
import { ApiError, errorMessage } from "./client";
import { MAX_CV_CHARS, MAX_NAME_CHARS, MAX_POSTING_CHARS } from "./limits";

describe("errorMessage", () => {
  const problem = (status: number, detail: string | null = null) =>
    new ApiError(status, { type: "about:blank", title: "Error", status, detail }, null);

  it("turns each kind of failure into a sentence", () => {
    expect(errorMessage(new ApiError(0, null, null))).toMatch(/Could not reach the API/);
    expect(errorMessage(problem(401))).toBe("The API key was not accepted.");
    expect(errorMessage(new ApiError(429, null, 30))).toBe("Too many requests. Try again in 30 s.");
    expect(errorMessage(problem(404, "Posting not found."))).toBe("Posting not found.");
    expect(errorMessage(new ApiError(503, null, null))).toMatch(/server failed \(503\)/);
    expect(errorMessage(new Error("boom"))).toBe("Something went wrong.");
  });

  it("lists the fields of a validation error", () => {
    const error = new ApiError(
      422,
      {
        type: "about:blank",
        title: "Unprocessable",
        status: 422,
        errors: [{ loc: ["body", "text"], msg: "Text is too long.", type: "too_long" }],
      },
      null,
    );
    expect(errorMessage(error)).toBe("Text is too long.");
  });
});

describe("limits", () => {
  it("match the API's schema", () => {
    const schemas = spec.components.schemas;
    expect(schemas.PostingCreate.properties.text.maxLength).toBe(MAX_POSTING_CHARS);
    expect(schemas.ProfileFromText.properties.text.maxLength).toBe(MAX_CV_CHARS);
    expect(schemas.ProfileFromText.properties.name.maxLength).toBe(MAX_NAME_CHARS);
  });
});
