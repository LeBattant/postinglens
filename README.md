# PostingLens

[![CI](https://github.com/LeBattant/postinglens/actions/workflows/ci.yml/badge.svg)](https://github.com/LeBattant/postinglens/actions/workflows/ci.yml)

PostingLens reads a job posting and turns it into structured requirements: skills (required and
nice-to-have), years of experience, languages, location, work mode, seniority, education and
deadline. It then matches them against a candidate profile and explains the fit. Extraction uses
OpenAI function calling: the model looks up canonical skill names and can search the user's
earlier postings (pgvector). Match scores are computed in code, and the model only writes the
explanation. An evaluation harness measures how accurate all of this is: a hand-labelled gold
set, repeated runs, an LLM judge, and checks in code.

**Status:** the backend (FastAPI, Postgres with pgvector, OpenAI) and the evaluation are done.
Deployment on AWS and a small React frontend come next ([roadmap](docs/roadmap.md)).

## Results

### Extraction: 40 gold postings, 3 runs each, `gpt-5-mini`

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

`gpt-5.1` (`judge_v2`) grades the explanations `gpt-5-mini` writes (`explain_v1`). Each pair is
a gold posting and a synthetic candidate profile, with overall scores from 43 to 100.

| | Mean (1 – 5) | Problems found |
|---|---|---|
| Faithfulness | 4.50 | "strong fit" for a score that does not support it: 4 of 20 |
| Usefulness | 4.65 | internal field names such as "work_mode" in the text: 3 of 20 |

Some rules have an exact answer: field names in the text, and a verdict word that has to fit
the score. Those are checked in code, and a proven violation lowers the judge's grade to what
its rubric says ([ADR-020](docs/decisions.md)).

**How far the judge can be trusted.** The judge is **not** calibrated against a person. Its
grades were compared with those of a second model (Claude Opus 5.5) on the same 20 explanations:

| | Exact | Within 1 point | Weighted kappa |
|---|---|---|---|
| Faithfulness | 80% | 100% | 0.85 |
| Usefulness | 20% | 85% | 0.28 |

So the judge can be relied on for faithfulness. For usefulness it is about one point more
lenient than the second model, and it never notices an explanation that lists every gap without
saying which matter most. The first judge prompt gave usefulness 5 to all 40 explanations it
graded. Measuring that led to the checks in code and to `judge_v2`.

### How the numbers were made, and what they do not show

- **The gold set.** 40 synthetic postings (no copied text), labelled to the rules in
  [eval/LABELLING.md](eval/LABELLING.md). They include the hard cases: "X or Y" skills,
  platform vs service ("AWS (Lambda, S3)"), qualifiers, postings in German, French and Dutch, prompt injections,
  agency postings, sparse postings. Drafted with Claude; every case reviewed by me.
- **Three runs per case.** The same posting can give a different answer (no `temperature` on
  this model). "Better in every run" means every v3 run beat every v2 run.
- **Optimistic for v3.** `extract_v3` was written after reading v2's errors on these same 40
  cases. Its examples are not taken from the gold postings, but a new set of unseen postings
  would be the fair test.
- **Scoring.** Exact match for single values (ignoring case and spacing; `null` only matches
  `null`); education only has to agree on the degree level; skills and languages get
  micro-averaged precision, recall and F1 after skill-name normalization. A failed extraction
  counts as wrong on every field ([ADR-016](docs/decisions.md)).
- **Reports.** Every run writes a report and a JSON file with every answer to
  [eval/reports](eval/reports), so any two runs can be compared again without paying for them.

### Reproducing

| Command | What it does | Cost |
|---|---|---|
| `make eval` | 40 cases × 3 runs, writes a report | about $0.25 |
| `make compare a=... b=...` | compares two saved runs on the current labels | free |
| `make judge` | explains 20 matches and grades them | about $0.15 |
| `make eval-smoke` | replays recorded answers through the whole eval; CI runs it on every push | free |

`make eval` and `make judge` print an estimated cost and ask before calling the API.

## Run it locally

Needs Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22.12 or newer, Docker and an
OpenAI API key.

```bash
make install web-install      # Python and frontend dependencies, the pre-commit hook
cp .env.example .env          # then set OPENAI_API_KEY
make up migrate seed demo=1   # Postgres with pgvector, the schema, skill aliases, a demo API key
make dev                      # the API on http://localhost:8000 (docs at /docs)
make web                      # in a second terminal: the app on http://localhost:5173
```

Sign in to the app with the demo API key that `seed demo=1` printed. `make test` runs the
backend's unit and integration tests (the integration tests need Docker), `make web-check` the
frontend's lint, type check, tests and build. `make api` runs the API from its Docker image and
the frontend's dev server next to it, instead of `make dev` and `make web` (the same ports;
`make down` stops them). After changing an endpoint or a model, `make types` regenerates the
frontend's API types; CI fails until they match.

## Design decisions

Every decision and its trade-offs is in [docs/decisions.md](docs/decisions.md). The main ones:

- Match scores are computed in code; the LLM only explains them, so a score never depends on the
  model ([ADR-014](docs/decisions.md)).
- Structured outputs with strict JSON schemas generated from the Pydantic models, so the schema
  and the validation cannot disagree, plus one repair attempt with the exact errors.
- Rate limiting per API key in Postgres, atomic under a row lock, because the API will run in
  many short-lived Lambda containers ([ADR-015](docs/decisions.md)).
- Untrusted text (postings, CVs) is always data in a tagged block, never instructions, and every
  tool can only read the current user's own data ([ADR-018](docs/decisions.md)).

Built with Claude Code as a coding assistant.
