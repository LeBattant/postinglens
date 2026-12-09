import { Link, useParams } from "react-router";
import { useProfile } from "../api/queries";
import { formatDate } from "../components/format";
import { Chips, ErrorMessage, Loading } from "../components/states";

function period(start: string | null, end: string | null): string {
  return `${start ?? "?"} – ${end ?? "now"}`;
}

export function ProfilePage() {
  const { profileId = "" } = useParams();
  const profile = useProfile(profileId);

  if (profile.isPending) return <Loading what="the profile" />;
  if (profile.isError)
    return <ErrorMessage error={profile.error} onRetry={() => void profile.refetch()} />;

  const { name, profile: p, created_at } = profile.data;
  const prefs = p.preferences;
  return (
    <div className="stack">
      <p>
        <Link to="/profiles">← All profiles</Link>
      </p>
      <header>
        <h1>{name}</h1>
        <p className="muted small">Created {formatDate(created_at)}</p>
      </header>
      {p.summary && <p>{p.summary}</p>}

      <section className="card" aria-labelledby="skills">
        <h2 id="skills">Skills</h2>
        <Chips items={p.skills} />
      </section>

      <section className="card" aria-labelledby="experience">
        <h2 id="experience">Experience</h2>
        {p.experience.length === 0 ? (
          <p className="muted">None listed.</p>
        ) : (
          <ul className="plain spaced">
            {p.experience.map((job, i) => (
              <li key={`${job.title}-${i}`}>
                <strong>{job.title}</strong>
                {job.company && ` · ${job.company}`}{" "}
                <span className="muted small">{period(job.start, job.end)}</span>
                {job.summary && <p className="small">{job.summary}</p>}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card" aria-labelledby="education">
        <h2 id="education">Education and languages</h2>
        <ul className="plain">
          {p.education.map((e, i) => (
            <li key={`${e.degree}-${i}`}>
              {e.degree}
              {e.field_of_study && ` in ${e.field_of_study}`}
              {e.institution && `, ${e.institution}`}
              {e.year && <span className="muted"> ({e.year})</span>}
            </li>
          ))}
          {p.languages.map((l) => (
            <li key={l.language}>
              {l.language}
              {l.level && <span className="muted"> · {l.level}</span>}
            </li>
          ))}
        </ul>
        {p.education.length === 0 && p.languages.length === 0 && (
          <p className="muted">None listed.</p>
        )}
      </section>

      <section className="card" aria-labelledby="preferences">
        <h2 id="preferences">Looking for</h2>
        <dl className="fields">
          <dt>Titles</dt>
          <dd>{prefs.titles.join(", ") || <span className="muted">Any</span>}</dd>
          <dt>Work modes</dt>
          <dd>{prefs.work_modes.join(", ") || <span className="muted">Any</span>}</dd>
          <dt>Locations</dt>
          <dd>{prefs.locations.join(", ") || <span className="muted">Any</span>}</dd>
          <dt>Seniority</dt>
          <dd>{prefs.seniority.join(", ") || <span className="muted">Any</span>}</dd>
        </dl>
      </section>
    </div>
  );
}
