import { useState, type SubmitEvent } from "react";
import { Link, useNavigate } from "react-router";
import { MAX_CV_CHARS } from "../api/limits";
import { useCreateProfileFromText, useProfiles } from "../api/queries";
import { formatDate } from "../components/format";
import { Empty, ErrorMessage, Loading, Pending } from "../components/states";
import { validateProfile } from "./validation";

export function ProfilesPage() {
  return (
    <div className="columns">
      <NewProfileForm />
      <section aria-labelledby="your-profiles">
        <h2 id="your-profiles">Your profiles</h2>
        <ProfileList />
      </section>
    </div>
  );
}

function NewProfileForm() {
  const navigate = useNavigate();
  const create = useCreateProfileFromText();
  const [name, setName] = useState("");
  const [text, setText] = useState("");
  const [problems, setProblems] = useState<{ name?: string; text?: string }>({});

  function submit(event: SubmitEvent) {
    event.preventDefault();
    const found = validateProfile(name, text);
    setProblems(found);
    if (found.name || found.text) return;
    create.mutate(
      { name: name.trim(), text },
      {
        onSuccess: (profile) => {
          void navigate(`/profiles/${profile.id}`);
        },
      },
    );
  }

  return (
    <form className="card" onSubmit={submit} noValidate aria-labelledby="new-profile">
      <h2 id="new-profile">New profile from a CV</h2>
      <label htmlFor="profile-name">Name</label>
      <input
        id="profile-name"
        value={name}
        onChange={(e) => {
          setName(e.target.value);
        }}
        placeholder="e.g. Backend CV"
        aria-invalid={problems.name !== undefined}
        aria-describedby="profile-name-help"
      />
      <p id="profile-name-help" className={problems.name ? "field-error" : "muted small"}>
        {problems.name ?? "Only for you, to tell profiles apart."}
      </p>
      <label htmlFor="profile-text">CV text</label>
      <textarea
        id="profile-text"
        rows={10}
        value={text}
        onChange={(e) => {
          setText(e.target.value);
        }}
        aria-invalid={problems.text !== undefined}
        aria-describedby="profile-text-help"
        placeholder="Paste a CV, or describe skills, experience and languages."
      />
      <p id="profile-text-help" className={problems.text ? "field-error" : "muted small"}>
        {problems.text ??
          `${text.length.toLocaleString()} / ${MAX_CV_CHARS.toLocaleString()} characters`}
      </p>
      {create.isPending && (
        <Pending label="Reading the CV" hint="The model structures it; usually 5 to 20 seconds." />
      )}
      {create.error && <ErrorMessage error={create.error} />}
      <button type="submit" disabled={create.isPending}>
        Create profile
      </button>
    </form>
  );
}

function ProfileList() {
  const profiles = useProfiles();
  if (profiles.isPending) return <Loading what="profiles" />;
  if (profiles.isError)
    return <ErrorMessage error={profiles.error} onRetry={() => void profiles.refetch()} />;
  if (profiles.data.items.length === 0) {
    return <Empty>No profiles yet. Create one from a CV to match postings against.</Empty>;
  }
  return (
    <ul className="list">
      {profiles.data.items.map((profile) => (
        <li key={profile.id}>
          <Link to={`/profiles/${profile.id}`}>
            <span className="list-title">{profile.name}</span>
            <span className="muted small">
              {profile.skills} skills · {formatDate(profile.updated_at)}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
