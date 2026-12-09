import { Link } from "react-router";

export function NotFound() {
  return (
    <div className="stack">
      <h1>Page not found</h1>
      <p>
        <Link to="/postings">Back to your postings</Link>
      </p>
    </div>
  );
}
