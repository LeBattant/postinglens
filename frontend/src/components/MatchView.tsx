import type { Schemas } from "../api/client";
import { scoreTone } from "./format";
import { Chips } from "./states";

type Match = Schemas["MatchRead"];

const DIMENSIONS: Record<Schemas["Dimension"], string> = {
  required_skills: "Required skills",
  nice_to_have_skills: "Nice-to-have skills",
  experience: "Experience",
  languages: "Languages",
  work_mode: "Work mode",
  location: "Location",
  seniority: "Seniority",
};

function skillLabel({ skill, via }: Schemas["SkillMatch"]): string {
  return via ? `${skill} (via ${via})` : skill;
}

/** A match: the overall score, the explanation, and the scores it is computed from. */
export function MatchView({ match, profileName }: { match: Match; profileName: string }) {
  const { scores } = match;
  return (
    <article className="match" aria-label={`Match with ${profileName}`}>
      <div className="score-row">
        <div className={`score ${scoreTone(match.overall)}`}>
          <span className="score-value">{match.overall}</span>
          <span className="score-max">/ 100</span>
        </div>
        <div>
          <p className="score-title">Match with {profileName}</p>
          <meter min={0} max={100} low={40} high={70} optimum={100} value={match.overall}>
            {match.overall} of 100
          </meter>
        </div>
      </div>

      {match.explanation ? (
        <p className="explanation">{match.explanation}</p>
      ) : (
        <p className="muted">
          No explanation this time
          {match.explanation_error ? ` (${match.explanation_error})` : ""}; the scores below are
          complete.
        </p>
      )}

      <table className="dimensions">
        <caption className="sr-only">Scores by dimension</caption>
        <thead>
          <tr>
            <th scope="col">Dimension</th>
            <th scope="col">Score</th>
            <th scope="col">Weight</th>
            <th scope="col">Why</th>
          </tr>
        </thead>
        <tbody>
          {scores.dimensions.map((d) => (
            <tr key={d.dimension}>
              <th scope="row">{DIMENSIONS[d.dimension]}</th>
              <td>
                {d.score === null ? <span className="muted">n/a</span> : Math.round(d.score * 100)}
              </td>
              <td>{Math.round(d.weight * 100)}%</td>
              <td className="small">{d.detail}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="skill-grid">
        <div>
          <h4>Required skills matched</h4>
          <Chips items={scores.matched_required.map(skillLabel)} tone="good" />
        </div>
        <div>
          <h4>Required skills missing</h4>
          <Chips items={scores.missing_required} tone="bad" />
        </div>
        <div>
          <h4>Nice to have matched</h4>
          <Chips items={scores.matched_nice_to_have.map(skillLabel)} tone="good" />
        </div>
        <div>
          <h4>Nice to have missing</h4>
          <Chips items={scores.missing_nice_to_have} />
        </div>
      </div>
    </article>
  );
}
