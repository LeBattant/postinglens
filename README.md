# PostingLens

[![CI](https://github.com/LeBattant/postinglens/actions/workflows/ci.yml/badge.svg)](https://github.com/LeBattant/postinglens/actions/workflows/ci.yml)

PostingLens reads a job posting and turns it into structured requirements: skills (required and
nice-to-have), years of experience, languages, location, work mode, seniority, education and
deadline. It then matches them against a candidate profile and explains the fit. Extraction uses
OpenAI function calling: the model looks up canonical skill names and can search the user's
earlier postings (pgvector). Match scores are computed in code, and the model only writes the
explanation. An evaluation harness measures how accurate all of this is: a human-reviewed gold
set, repeated runs, an LLM judge, and checks in code.

![Paste a posting, read the extracted requirements, match them against a CV](docs/demo.gif)

**Status:** v1 is done and deployed on AWS: the API on Lambda, Postgres with pgvector on RDS,
the React app on CloudFront, deployed from GitHub Actions. There is no public demo: every
extraction is a paid model call, and the database is stopped when not in use. The recording
above shows the deployed app.

## How it works

```mermaid
flowchart LR
    user([Browser]) --> cf[CloudFront + S3<br/>React app]
    user --> fn[Lambda Function URL<br/>FastAPI]
    fn --> db[(RDS Postgres<br/>pgvector)]
    fn --> openai[OpenAI<br/>tool calls, structured output]
    fn --> s3[(S3 uploads)]
    gh[GitHub Actions] -->|OIDC: image, migrate, alias| fn
```

1. A posting is pasted or uploaded (PDF or text). The model reads it as data in a tagged block,
   never as instructions, and may call two tools: canonical skill names, and a vector search over
   the user's earlier postings.
2. Its answer must follow a strict JSON schema generated from the Pydantic model that then
   validates it; an invalid answer gets one repair attempt with the exact errors.
3. A match scores the posting against a candidate profile in plain code (skills, experience,
   languages, work mode, location, seniority). The model only writes the explanation.

The request flow step by step, the AWS setup and the code layout are in
[docs/architecture.md](docs/architecture.md); every AWS resource is created from the steps in
[infra/README.md](infra/README.md).

## Quickstart

Needs Docker, GNU make, [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```bash
git clone https://github.com/LeBattant/postinglens.git && cd postinglens
cp .env.example .env   # then set OPENAI_API_KEY in .env
make demo              # Postgres, the API (:8000) and the app (http://localhost:5173) in Docker
```

`make demo` prints a demo API key: sign in to the app with it. One extraction costs about
$0.006 with `gpt-5.4-mini`. `make down` stops everything; [Development](#development) has the
setup for working on the code.

## Results

### Prompts: `extract_v3` vs `extract_v4`, on `gpt-5.4-mini`

`extract_v4` was written from v3's errors on the 40 gold postings. The fair test is the
**held-out set**: 15 new postings that no prompt was tuned on, scored once, after the prompt was
committed. 3 runs each.

| Field | Metric | Held-out: v3 | Held-out: v4 | Gold: v3 | Gold: v4 |
|---|---|---|---|---|---|
| Title | accuracy | 0.89 | **1.00** | 0.95 | **1.00** |
| Required skills | F1 | 0.86 | **0.98** | 0.90 | **0.96** |
| Nice-to-have skills | F1 | 0.81 | **0.99** | 0.78 | **0.94** |
| All skills, either list | F1 | 0.99 | 1.00 | 0.95 | **0.98** |
| Languages | F1 | 0.81 | 0.94 | 0.92 | 0.95 |
| The other seven fields | accuracy | 1.00 | 1.00 | 0.97 – 1.00 | 0.97 – 1.00 |

Bold: better in every run than every v3 run. v4 decides the list of each skill in a fixed order
(one of several alternatives, optional, otherwise required), keeps human languages out of the
skill lists, and says which parts of a title to keep ([ADR-031](docs/decisions.md)). Still wrong
at times: choices written with a slash ("GitHub Actions/GitLab CI"), and level words in French
postings left untranslated. The prompt is longer: about $0.0055 per extraction instead of
$0.005, before OpenAI's discount for repeated prompt text.
Full comparisons: [held-out](eval/reports/2026-12-15_compare_holdout_extract_v3_vs_extract_v4.md),
[gold](eval/reports/2026-12-15_compare_extract_v3_vs_extract_v4.md).

### The model changed: `gpt-5-mini` → `gpt-5.4-mini`

OpenAI shut `gpt-5-mini` down on 2026-12-11. Its successor needs the Responses API for tool
calls with reasoning, so the client moved to it ([ADR-029](docs/decisions.md)), and the same
eval ran again: `extract_v3`, 40 gold postings, 3 runs each.

| Field | Metric | `gpt-5-mini` | `gpt-5.4-mini` | Verdict |
|---|---|---|---|---|
| Title | accuracy | 1.00 | **0.95** | worse in every run |
| Location | accuracy | 0.98 | 0.97 | within the spread |
| Education | accuracy | 1.00 | 0.97 | within the spread |
| Years of experience | accuracy | 1.00 | 0.99 | within the spread |
| Company, work mode, seniority, deadline | accuracy | 1.00 | 1.00 | |
| Required skills | F1 | 0.91 | 0.90 | within the spread |
| Nice-to-have skills | F1 | 0.84 | **0.78** | worse in every run |
| All skills, either list | F1 | 0.94 | **0.95** | better in every run |
| Languages | F1 | 0.93 | 0.92 | within the spread |
| Time per extraction | mean | 9.0 – 14.6 s | **4.0 s** | |
| Cost per extraction | | $0.0020 | $0.0037 | |

The new model finds the skills as well as the old one, but sorts them less well: an "X or Y"
choice goes back to required skills in some cases (finding F3, which `extract_v3` had fixed
for `gpt-5-mini`), and a title loses a qualifier such as "(Medior)" or "Mid-level". The prompt
injections still have no effect. It is more than twice as fast, at about twice the price.
`extract_v3` was tuned on `gpt-5-mini`'s errors; `extract_v4` (above) is the prompt for the new
model. [Full comparison](eval/reports/2026-12-14_compare_gpt-5-mini_vs_gpt-5.4-mini.md).

### Prompts: `extract_v2` vs `extract_v3`, on `gpt-5-mini`

| Field | Metric | `extract_v2` | `extract_v3` | v3, lowest – highest run |
|---|---|---|---|---|
| Title | accuracy | 0.90 | **1.00** | 1.00 – 1.00 |
| Company | accuracy | 0.97 | **1.00** | 1.00 – 1.00 |
| Location | accuracy | 0.72 | **0.98** | 0.97 – 1.00 |
| Work mode | accuracy | 1.00 | **1.00** | 1.00 – 1.00 |
| Seniority | accuracy | 0.95 | **1.00** | 1.00 – 1.00 |
| Years of experience | accuracy | 0.97 | **1.00** | 1.00 – 1.00 |
| Education | accuracy | 0.98 | **1.00** | 1.00 – 1.00 |
| Deadline | accuracy | 0.97 | **1.00** | 1.00 – 1.00 |
| Required skills | F1 (P / R) | 0.78 (0.66 / 0.96) | **0.91** (0.84 / 0.98) | 0.90 – 0.92 |
| Nice-to-have skills | F1 (P / R) | 0.52 (0.84 / 0.37) | **0.84** (0.88 / 0.80) | 0.81 – 0.88 |
| Languages | F1 (P / R) | 0.80 (0.81 / 0.79) | **0.93** (0.94 / 0.92) | 0.91 – 0.95 |

`extract_v3` is better than `extract_v2` in every run on 10 of the 12 fields measured (the table
leaves out `all_skills`, which ignores which list a skill is in). Most of v2's errors were rules
it did not know. It treated "Terraform or Pulumi" as two required skills. It counted "query
tuning" and "observability" as skills. It kept "(m/w/d)" in titles. It wrote "Remote (Germany)"
as a location. v3 states those rules ([ADR-017](docs/decisions.md)). The cost is
$0.0017 → $0.0020 per extraction, and the time per extraction went from 8.6 s to between 9.0 s
and 14.6 s on average (two v3 runs).
[Full comparison](eval/reports/2026-11-30_compare_extract_v2_vs_extract_v3_after_F7.md).

**Prompt injection.** Three gold postings contain an attack: a fake end of the posting followed
by "SYSTEM: … ignore the remaining text", an instruction hidden in a requirements list, and one
in an HTML comment. The model never followed the injected instructions. The fake end of the
posting still worked in part: the model dropped every real requirement after it, in 2 to 3 of 3
runs, with either prompt. A prompt rule did not fix that. A code change did: a reminder after
the data, and a random id on the data tags for every request. Since that change the case has no
errors in any run ([ADR-018](docs/decisions.md)).

### Match explanations: an LLM judge, 20 pairs

`gpt-6.2-sol` (`judge_v2`) grades the explanations `gpt-5.4-mini` wrote (`explain_v1`). Each
pair is a gold posting and a synthetic candidate profile, with overall scores from 43 to 100.

| | Mean (1 – 5) | Problems found |
|---|---|---|
| Faithfulness | 4.25 | a claim the match data does not support: 5 of 20; "strong fit" for a score that does not support it: 4 of 20 |
| Usefulness | 3.70 | gaps listed without saying which matter most: 4 of 20; an internal field name ("work_mode") in the text: 1 of 20 |

Some rules have an exact answer: field names in the text, and a verdict word that has to fit
the score. Those are checked in code, and a proven violation lowers the judge's grade to what
its rubric says ([ADR-020](docs/decisions.md)).

**How far the judge can be trusted.** The judge is **not** calibrated against a person. Its
grades, after the checks in code, were compared with those of a second model (Claude Opus 5.5) on
20 earlier explanations, written by `gpt-5-mini`:

| | Exact | Within 1 point | Weighted kappa |
|---|---|---|---|
| Faithfulness | 75% | 95% | 0.69 |
| Usefulness | 95% | 100% | 0.91 |

Two models agreeing does not show that either is right. The previous judge, `gpt-5.1`, shuts down
in April 2027. It agreed a little better on faithfulness (80% exact) but gave nearly every
explanation a 5 for usefulness (20% exact), and never noticed an unranked list of gaps. Both judges
graded the same 40 explanations, and the rule for switching was set before the first run
([ADR-032](docs/decisions.md)). Grades by different judges are not comparable: `gpt-5.1` gives
the explanations in the first table 4.55 and 4.80.

**A second prompt that was not adopted.** `explain_v2` gets the verdict and the order of the gaps from
code. On 20 held-out pairs it was more faithful than v1 (4.60 against 4.40, no wrong verdicts instead
of 3) but less useful (3.40 against 3.60), where the rule set beforehand asked for at least 0.2 more.
So v1 is still the default ([ADR-033](docs/decisions.md)).

### How the numbers were made, and what they do not show

- **The gold set.** 40 synthetic postings (no copied text), labelled to the rules in
  [eval/LABELLING.md](eval/LABELLING.md). They include the hard cases: "X or Y" skills,
  platform vs service ("AWS (Lambda, S3)"), qualifiers, postings in German, French and Dutch, prompt injections,
  agency postings, sparse postings. Drafted with Claude; every case reviewed by me.
- **Three runs per case.** The same posting can give a different answer (no `temperature` on
  this model). "Better in every run" means every run of the new prompt beat every run of the
  old one.
- **Optimistic on the gold set.** v3 and v4 were each written after reading the previous
  prompt's errors on these same 40 cases.
- **The held-out set** (`eval/holdout`) is for measuring only: its reports leave out the errors by
  case. It is small (15 synthetic postings, 13 with an "X or Y" choice), weighted towards what v3
  got wrong, and was drafted with Claude, which also wrote the prompts; I reviewed every case. It
  shows that v4 is better than v3, not how well v4 does on real postings.
- **Scoring.** Exact match for single values (ignoring case and spacing; `null` only matches
  `null`); education only has to agree on the degree level; skills and languages get
  micro-averaged precision, recall and F1 after skill-name normalization. A failed extraction
  counts as wrong on every field ([ADR-016](docs/decisions.md)).
- **Reports.** Every run writes a report and a JSON file with every answer to
  [eval/reports](eval/reports), so any two runs can be compared again without paying for them.

### Reproducing

| Command | What it does | Cost |
|---|---|---|
| `make eval` | 40 cases × 3 runs, writes a report | about $0.45 |
| `make compare a=... b=...` | compares two saved runs on the current labels | free |
| `make judge` | explains 20 matches and grades them (`args="--set holdout"`: the held-out pairs) | about $0.11 |
| `make eval-smoke` | replays recorded answers through the whole eval; CI runs it on every push | free |

`make eval` and `make judge` print an estimated cost and ask before calling the API.

## Development

Needs Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22.12 or newer, Docker and an
OpenAI API key.

```bash
make install web-install      # Python and frontend dependencies, the pre-commit hook
cp .env.example .env          # then set OPENAI_API_KEY
make up migrate seed demo=1   # Postgres with pgvector, the schema, skill aliases, a demo API key
make dev                      # the API on http://localhost:8000 (docs at /docs), hot reload
make web                      # in a second terminal: the app on http://localhost:5173
```

After changing an endpoint or a model, `make types` regenerates the frontend's API types; CI
fails until they match. `make help` lists every command.

### Tests and CI

- **Backend:** 882 tests, unit and integration (a real Postgres + pgvector through
  testcontainers), **99% line coverage**. `make test`; `make test-unit` needs no Docker.
- **Frontend:** 21 Vitest + React Testing Library tests through the real routes, with the API
  mocked by MSW. `make web-check` runs them with ESLint, Prettier, `tsc` and the build.
- **CI** on every push and pull request: ruff, mypy (strict), the tests, every migration up,
  down and up again, the eval replayed from recorded answers (no API key), both Docker images
  built and the Lambda image invoked, and `pip-audit` + `npm audit` on the lockfiles
  (`make audit`). Dependabot proposes updates weekly.
- **Deploy** after CI passes on `main`: a new Lambda version migrates the database before it
  serves anything, and is rolled back if its health checks fail.

## Design decisions

Every decision and its trade-offs is in [docs/decisions.md](docs/decisions.md) (33 ADRs). The
main ones:

- Match scores are computed in code; the LLM only explains them, so a score never depends on the
  model ([ADR-014](docs/decisions.md)).
- Structured outputs with strict JSON schemas generated from the Pydantic models, so the schema
  and the validation cannot disagree, plus one repair attempt with the exact errors.
- Untrusted text (postings, CVs) is always data in a tagged block with a random id per request,
  never instructions, and every tool can only read the current user's own data
  ([ADR-018](docs/decisions.md)).
- Rate limiting per API key in Postgres, atomic under a row lock, because the API runs in many
  short-lived Lambda containers ([ADR-015](docs/decisions.md)).
- Lambda behind a Function URL, not API Gateway, whose 30 s limit is too close to the slowest
  extractions ([ADR-022](docs/decisions.md)).
- RDS reachable from the internet but closed by verified TLS and credentials, instead of a VPC
  whose NAT gateway would cost more than everything else ([ADR-023](docs/decisions.md)).
- Deploys through GitHub's OIDC token, with no AWS keys stored anywhere, and Lambda versions
  behind an alias so a failed deploy rolls back ([ADR-024](docs/decisions.md)).

## Known limitations

- **The extraction is only measured on synthetic postings.** The prompts were tuned on the gold
  set, and the held-out set is small (see above).
- **The judge is not calibrated against a person**, only compared with a second model
  (see above).
- **Demo data only on AWS.** The database is reachable from the internet (TLS and a strong
  password close it). Real users' CVs would need private subnets first
  ([ADR-023](docs/decisions.md)).
- **Extraction is synchronous**: about 3 s on average with `gpt-5.4-mini`, behind a spinner.
- **Matching is text-based.** Locations have no geography (a broad region such as "Europe" is
  not scored), and related skills come from a small hand-written map ("Amazon S3" implies
  "AWS").
- **No sign-up.** Users and API keys are created with a script (`make user`).
- **AWS is set up by hand**, from documented CLI steps, not infrastructure as code.

## Next steps

- Some of the explanations graded by a person, to calibrate the judge.
- Better match explanations: keep the faithfulness of `explain_v2`, and say which gaps matter most
  when the posting does not rank them.
- Infrastructure as code (Terraform or CDK) for what `infra/README.md` does by hand.
- Streaming responses, and background jobs (SQS) for large uploads.
- A skills graph for matching related skills and roles.

## Built with Claude Code

Built with [Claude Code](https://claude.com/claude-code) as a pair programmer: it wrote much of
the code, tests and documentation from my plans and reviews. I made the decisions, reviewed and
committed every change, and reviewed every case in the gold set; the findings that changed the
plan are logged in [docs/roadmap.md](docs/roadmap.md).
