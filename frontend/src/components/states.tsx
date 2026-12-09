import { useEffect, useState, type ReactNode } from "react";
import { ApiError, errorMessage } from "../api/client";

/** An error from the API, with a retry button when retrying can help. */
export function ErrorMessage({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const requestId = error instanceof ApiError ? error.problem?.request_id : null;
  return (
    <div className="error" role="alert">
      <p>{errorMessage(error)}</p>
      {requestId && <p className="muted small">Request ID: {requestId}</p>}
      {onRetry && (
        <button type="button" className="secondary" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

/** Work in progress, with the seconds so far: extraction takes 10 to 30 s (ADR-022). */
export function Pending({ label, hint }: { label: string; hint?: string }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = window.setInterval(() => {
      setSeconds((s) => s + 1);
    }, 1000);
    return () => {
      window.clearInterval(timer);
    };
  }, []);
  return (
    <div className="pending" role="status">
      <span className="spinner" aria-hidden="true" />
      <div>
        <p>
          {label}… <span className="muted">{seconds} s</span>
        </p>
        {hint && <p className="muted small">{hint}</p>}
      </div>
    </div>
  );
}

export function Loading({ what }: { what: string }) {
  return (
    <p className="muted" role="status">
      Loading {what}…
    </p>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <div className="empty">{children}</div>;
}

export function Chips({ items, tone }: { items: string[]; tone?: "good" | "bad" }) {
  if (items.length === 0) {
    return <span className="muted">None</span>;
  }
  return (
    <ul className="chips">
      {items.map((item) => (
        <li key={item} className={tone ? `chip ${tone}` : "chip"}>
          {item}
        </li>
      ))}
    </ul>
  );
}
