import { useState, type SubmitEvent } from "react";
import { Link, useParams } from "react-router";
import type { Schemas } from "../api/client";
import {
  useCreateMatch,
  useExtract,
  useExtractions,
  useMatches,
  usePosting,
  useProfiles,
} from "../api/queries";
import { MatchView } from "../components/MatchView";
import { RequirementsView } from "../components/Requirements";
import { formatDate } from "../components/format";
import { Empty, ErrorMessage, Loading, Pending } from "../components/states";

export function PostingPage() {
  const { postingId = "" } = useParams();
  const posting = usePosting(postingId);

  if (posting.isPending) return <Loading what="the posting" />;
  if (posting.isError)
    return <ErrorMessage error={posting.error} onRetry={() => void posting.refetch()} />;

  const { data } = posting;
  return (
    <div className="stack">
      <p>
        <Link to="/postings">← All postings</Link>
      </p>
      <header>
        <h1>{data.original_filename ?? "Pasted posting"}</h1>
        <p className="muted small">
          {data.source === "upload" ? "Uploaded" : "Pasted"} {formatDate(data.created_at)}
        </p>
      </header>
      <details className="card">
        <summary>Posting text</summary>
        <pre className="raw-text">{data.raw_text}</pre>
      </details>
      <ExtractionPanel postingId={postingId} />
    </div>
  );
}

function ExtractionPanel({ postingId }: { postingId: string }) {
  const extractions = useExtractions(postingId);
  const extract = useExtract(postingId);

  const run = () => {
    extract.mutate();
  };

  let body;
  if (extract.isPending) {
    body = (
      <Pending
        label="Extracting the requirements"
        hint="The model reads the posting and checks skill names; this usually takes 10 to 30 seconds."
      />
    );
  } else if (extractions.isPending) {
    body = <Loading what="extractions" />;
  } else if (extractions.isError) {
    body = <ErrorMessage error={extractions.error} onRetry={() => void extractions.refetch()} />;
  } else {
    const latest = extractions.data.items[0];
    body = (
      <>
        {/* A failed attempt is stored and listed, so it shows below; the 502 itself adds nothing. */}
        {extract.error && !latest?.error && <ErrorMessage error={extract.error} onRetry={run} />}
        {latest ? (
          <LatestExtraction extraction={latest} onRun={run} />
        ) : (
          <Empty>
            <p>No requirements extracted yet.</p>
            <button type="button" onClick={run}>
              Extract requirements
            </button>
          </Empty>
        )}
      </>
    );
  }

  const latest = extractions.data?.items[0];
  return (
    <>
      <section className="card" aria-labelledby="requirements">
        <h2 id="requirements">Requirements</h2>
        {body}
      </section>
      {!extract.isPending && latest?.status === "succeeded" && <MatchPanel postingId={postingId} />}
    </>
  );
}

function LatestExtraction({
  extraction,
  onRun,
}: {
  extraction: Schemas["ExtractionRead"];
  onRun: () => void;
}) {
  if (extraction.status === "failed" || !extraction.data) {
    return (
      <div className="error" role="alert">
        <p>The last extraction failed{extraction.error ? `: ${extraction.error}` : "."}</p>
        <button type="button" className="secondary" onClick={onRun}>
          Try again
        </button>
      </div>
    );
  }
  return (
    <>
      <RequirementsView data={extraction.data} />
      <div className="meta-row">
        <span className="muted small">
          {extraction.model} · {extraction.prompt_version} · {formatDate(extraction.created_at)}
        </span>
        <button type="button" className="secondary" onClick={onRun}>
          Extract again
        </button>
      </div>
    </>
  );
}

function MatchPanel({ postingId }: { postingId: string }) {
  const profiles = useProfiles();
  const matches = useMatches(postingId);
  const createMatch = useCreateMatch(postingId);
  const [chosen, setChosen] = useState("");

  let body;
  if (profiles.isPending) {
    body = <Loading what="profiles" />;
  } else if (profiles.isError) {
    body = <ErrorMessage error={profiles.error} onRetry={() => void profiles.refetch()} />;
  } else if (profiles.data.items.length === 0) {
    body = (
      <Empty>
        <p>No profile to match against yet.</p>
        <Link to="/profiles">Create a profile from a CV</Link>
      </Empty>
    );
  } else {
    const items = profiles.data.items;
    const profileId = chosen || (items[0]?.id ?? "");
    const names = new Map(items.map((p) => [p.id, p.name]));
    const submit = (event: SubmitEvent) => {
      event.preventDefault();
      createMatch.mutate(profileId);
    };
    const [latest, ...earlier] = matches.data?.items ?? [];
    body = (
      <>
        <form className="inline-form" onSubmit={submit}>
          <label htmlFor="profile">Profile</label>
          <select
            id="profile"
            value={profileId}
            onChange={(e) => {
              setChosen(e.target.value);
            }}
          >
            {items.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <button type="submit" disabled={createMatch.isPending}>
            Match
          </button>
        </form>
        {createMatch.isPending && (
          <Pending label="Scoring and explaining" hint="Usually a few seconds." />
        )}
        {createMatch.error && (
          <ErrorMessage
            error={createMatch.error}
            onRetry={() => {
              createMatch.mutate(profileId);
            }}
          />
        )}
        {matches.isError && (
          <ErrorMessage error={matches.error} onRetry={() => void matches.refetch()} />
        )}
        {!createMatch.isPending && latest && (
          <MatchView match={latest} profileName={names.get(latest.profile_id) ?? "a profile"} />
        )}
        {earlier.length > 0 && (
          <details>
            <summary>Earlier matches ({earlier.length})</summary>
            <ul className="plain">
              {earlier.map((m) => (
                <li key={m.id}>
                  <strong>{m.overall}</strong> with {names.get(m.profile_id) ?? "a deleted profile"}{" "}
                  <span className="muted small">· {formatDate(m.created_at)}</span>
                </li>
              ))}
            </ul>
          </details>
        )}
      </>
    );
  }

  return (
    <section className="card" aria-labelledby="match">
      <h2 id="match">Match against a profile</h2>
      {body}
    </section>
  );
}
