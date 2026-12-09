import type { ReactNode } from "react";
import type { Schemas } from "../api/client";
import { Chips } from "./states";

type Requirements = Schemas["PostingRequirements"];

function years({ min, max }: Requirements["years_of_experience"]): string | null {
  if (min !== null && max !== null) return min === max ? `${min} years` : `${min}–${max} years`;
  if (min !== null) return `${min}+ years`;
  if (max !== null) return `Up to ${max} years`;
  return null;
}

function capitalize(value: string | null): string | null {
  return value ? value.charAt(0).toUpperCase() + value.slice(1) : null;
}

function Field({ label, value }: { label: string; value: ReactNode }) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{value ?? <span className="muted">Not stated</span>}</dd>
    </>
  );
}

/** The fields extracted from a posting, with "Not stated" where the posting says nothing. */
export function RequirementsView({ data }: { data: Requirements }) {
  return (
    <div className="requirements">
      <dl className="fields">
        <Field label="Title" value={data.title} />
        <Field label="Company" value={data.company} />
        <Field label="Location" value={data.location} />
        <Field label="Work mode" value={capitalize(data.work_mode)} />
        <Field label="Seniority" value={capitalize(data.seniority)} />
        <Field label="Experience" value={years(data.years_of_experience)} />
        <Field label="Education" value={data.education} />
        <Field label="Deadline" value={data.deadline} />
      </dl>
      <h4>Required skills</h4>
      <Chips items={data.required_skills} />
      <h4>Nice to have</h4>
      <Chips items={data.nice_to_have_skills} />
      <h4>Languages</h4>
      {data.languages.length === 0 ? (
        <span className="muted">None</span>
      ) : (
        <ul className="plain">
          {data.languages.map((l) => (
            <li key={l.language}>
              {l.language}
              {l.level && ` (${l.level})`}
              {!l.required && <span className="muted"> · preferred</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
