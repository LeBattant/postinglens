import { Link } from "react-router";
import { usePostings } from "../api/queries";
import { formatDate } from "../components/format";
import { Empty, ErrorMessage, Loading } from "../components/states";
import { NewPostingForm } from "./NewPostingForm";

export function PostingsPage() {
  return (
    <div className="columns">
      <NewPostingForm />
      <section aria-labelledby="your-postings">
        <h2 id="your-postings">Your postings</h2>
        <PostingList />
      </section>
    </div>
  );
}

function PostingList() {
  const postings = usePostings();
  if (postings.isPending) return <Loading what="postings" />;
  if (postings.isError)
    return <ErrorMessage error={postings.error} onRetry={() => void postings.refetch()} />;

  const { items, total } = postings.data;
  if (items.length === 0) {
    return <Empty>No postings yet. Paste or upload one to start.</Empty>;
  }
  return (
    <>
      <ul className="list">
        {items.map((posting) => (
          <li key={posting.id}>
            <Link to={`/postings/${posting.id}`}>
              <span className="list-title">{posting.original_filename ?? posting.preview}</span>
              <span className="muted small">
                {posting.source === "upload" ? "Uploaded" : "Pasted"} ·{" "}
                {formatDate(posting.created_at)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {total > items.length && (
        <p className="muted small">
          Showing the newest {items.length} of {total}.
        </p>
      )}
    </>
  );
}
