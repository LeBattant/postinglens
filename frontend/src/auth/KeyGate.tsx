import { useMutation } from "@tanstack/react-query";
import { useState, type SubmitEvent, type ReactNode } from "react";
import { ApiError } from "../api/client";
import { fetchMe } from "../api/queries";
import { ErrorMessage } from "../components/states";
import { useApiKey } from "./context";

/** Shows the app with a key, or the form that asks for one. */
export function KeyGate({ children }: { children: ReactNode }) {
  const { key } = useApiKey();
  return key ? children : <KeyForm />;
}

function KeyForm() {
  const { notice, signIn } = useApiKey();
  const [candidate, setCandidate] = useState("");
  const [remember, setRemember] = useState(false);
  const [touched, setTouched] = useState(false);
  const check = useMutation({
    mutationFn: fetchMe,
    onSuccess: (_me, key) => {
      signIn(key, remember);
    },
  });

  const trimmed = candidate.trim();
  const invalid = touched && trimmed === "";

  function submit(event: SubmitEvent) {
    event.preventDefault();
    setTouched(true);
    if (trimmed !== "") {
      check.mutate(trimmed);
    }
  }

  const refused = check.error instanceof ApiError && check.error.status === 401;
  return (
    <main className="narrow">
      <h1>PostingLens</h1>
      <p>
        Paste a job posting, get its requirements as structured fields, and see how well a profile
        matches them.
      </p>
      <form className="card" onSubmit={submit} noValidate>
        <h2>Sign in with your API key</h2>
        {notice && (
          <p className="notice" role="alert">
            {notice}
          </p>
        )}
        <label htmlFor="api-key">API key</label>
        <input
          id="api-key"
          type="password"
          autoComplete="off"
          value={candidate}
          onChange={(e) => {
            setCandidate(e.target.value);
          }}
          aria-invalid={invalid || refused}
          aria-describedby="api-key-help"
        />
        <p id="api-key-help" className="muted small">
          {invalid
            ? "Enter your API key."
            : "Created with make user, or given to you for the demo."}
        </p>
        <label className="inline">
          <input
            type="checkbox"
            checked={remember}
            onChange={(e) => {
              setRemember(e.target.checked);
            }}
          />
          Remember on this device
        </label>
        {check.error && !refused && <ErrorMessage error={check.error} />}
        {refused && (
          <p className="error" role="alert">
            This key was not accepted.
          </p>
        )}
        <button type="submit" disabled={check.isPending}>
          {check.isPending ? "Checking…" : "Sign in"}
        </button>
      </form>
    </main>
  );
}
