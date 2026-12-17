# PostingLens roadmap

Build plan for v1, in order. A step is ticked when its work is merged to `main`
(or done, for steps outside the repo). Notes under a step record decisions that changed the plan.

**Legend:** `[x]` done · `[ ]` not done · 🔄 in review (PR open, not merged yet)

## Progress

| Phase | Goal | Status |
|---|---|---|
| 0 | Housekeeping: tooling, CI, ADR log | ✅ 6 / 6 |
| 1 | Local backend core (week 1) | ✅ 11 / 11 |
| 2 | Matching and evaluation (week 2) | ✅ 10 / 10 |
| 3 | Ship on AWS and frontend (week 3) | ✅ 10 / 10 |
| S | Stretch goals (only after v1 is deployed) | 0 / 4 |

---

## Phase 0: Housekeeping

- [x] **0.1 AWS cost control**
  - [x] MFA on the root account; admin user through IAM Identity Center
  - [x] AWS Budget ($10–20/month) with email alerts at 50%, 80%, 100%
- [x] **0.2 Tool config** in `pyproject.toml`: ruff (lint + format), mypy strict with the
  pydantic plugin, pytest with coverage
- [x] **0.3 Pre-commit** hooks: file hygiene, private-key detection, ruff, mypy (through
  `uv run`, so the versions match CI)
- [x] **0.4 Minimal app:** `Settings` in `app/core/config.py`, `create_app()` factory,
  `GET /health`, first test
- [x] **0.5 CI** (`.github/workflows/ci.yml`): `uv sync --locked` → ruff → format check → mypy
  → pytest; badge in the README
- [x] **0.6 ADR log** (`docs/decisions.md`) with a template and ADR-001 (uv)

## Phase 1: Local backend core (week 1)

Done when you can paste a posting into `/docs` and get a stored extraction, the tool loop's
unit tests pass, and CI runs lint, mypy, unit and integration tests.

- [x] **1.1 Local infra**
  - [x] `docker-compose.yml`: `pgvector/pgvector:0.8.0-pg17` with a healthcheck and a volume
  - [x] `.env.example` documenting every variable the code reads
  - [x] `Makefile`: `dev`, `test`, `lint`, `format`, `typecheck`, `check`, `up`, `down`,
    `logs`, `db-shell`, `db-reset`
  - [x] ADR-002: local development stack
  - Note: MinIO was dropped (no maintained community images since late 2025). Uploads use
    a storage interface instead: filesystem locally, S3 on AWS, tested with `moto` (see 1.5).
  - Note: the API runs on the host (`make dev`) until the Dockerfile exists (3.1).
- [x] **1.2 Database layer**
  - [x] SQLAlchemy 2.0 models for the 8 tables: users, api_keys, profiles, postings,
    extractions (with prompt version + model), chunks (with embedding), skill_aliases, llm_calls
  - [x] Indexes on every foreign key; HNSW cosine index on `chunks.embedding`
  - [x] Alembic in `app/db/migrations/`; the first migration creates the `vector` extension
  - [x] `alembic upgrade head` / `downgrade base` both run cleanly; `alembic check` reports no drift
  - [x] CI `migrations` job: upgrade → check → downgrade → upgrade against a real Postgres
  - [x] Make targets: `migrate`, `migration m="..."`, `db-downgrade`, `db-check`
  - [x] ADR-003 (sync SQLAlchemy, UUID keys, VARCHAR+CHECK enums) and ADR-004 (HNSW vs IVFFlat)
- [x] **1.3 Observability basics**
  - [x] `app/core/logging.py`: JSON logs (stdlib formatter); uvicorn logs routed through it
  - [x] Request-ID middleware (`X-Request-ID` or a new UUID) stored in a `contextvar`, added
    to every log line and echoed in the response header; unsafe incoming IDs are replaced
  - [x] One access log line per request: method, path, status, duration
  - [x] `GET /ready`: runs `SELECT 1`, returns 503 when the database is down (no details leaked)
  - [x] 5 s database connect timeout so `/ready` fails fast
  - [x] ADR-005: structured logging and request IDs
  - Note: the local `DATABASE_URL` uses `127.0.0.1`, not `localhost`. The connect timeout
    applies to each address `localhost` resolves to (IPv6 + IPv4), which doubled the wait.
- [x] **1.4 Auth and error handling**
  - [x] `app/core/security.py`: generate `pl_<random>` keys, store only their SHA-256
  - [x] `get_current_user` dependency reading `X-API-Key`; 401 when missing, invalid or revoked;
    `last_used_at` written at most every 5 minutes
  - [x] `GET /me` as the first protected endpoint
  - [x] Problem+json (RFC 9457) for 400 / 401 / 403 / 404 / 405 / 422 / 429 / 500, documented in
    the OpenAPI schema; 500s handled in the middleware so they keep the request ID
  - [x] `scripts/create_user.py` (`make user name="..."`) that prints a new key once
  - [x] ADR-006: API key authentication and error format
  - Note: the integration-test fixture from 1.11 was pulled forward (testcontainers + Alembic +
    per-test rollback), because auth needs real database lookups. CI runs it after unit tests.
- [x] **1.5 Posting ingest**
  - [x] `POST /postings` (JSON text) and `POST /postings/upload` (multipart PDF/TXT)
  - [x] Upload validation: type from magic bytes (415 on mismatch), 5 MB limit (413), 20 PDF
    pages, encrypted / text-less PDFs rejected, cleaned display file name; storage key is
    generated, never the file name
  - [x] `Storage` protocol: filesystem backend locally, S3 backend (`boto3`) on AWS, S3 backend
    unit-tested with `moto`; file deleted again if the database insert fails
  - [x] `GET /postings` (paginated, newest first) and `GET /postings/{id}`, every query scoped to
    the user; another user's posting returns 404
  - [x] ADR-007: posting ingest and upload handling
  - Note: two endpoints instead of one, so OpenAPI (and the generated frontend types) describe
    both request bodies. See ADR-007.
  - Note: a flaky test exposed that `now()` is the transaction start time. Timestamps now use
    `clock_timestamp()` (new migration), and `alembic check` compares server defaults too.
- [x] **1.6 LLM client wrapper** (verified live with `make llm-smoke`)
  - [x] `LLMClient` protocol: `chat(messages, tools)` and `embed(texts)`, with provider-neutral
    types in `app/llm/types.py`
  - [x] `OpenAIClient`: 25 s timeout, `tenacity` backoff on 429/5xx/timeouts (honours
    `Retry-After`), SDK retries off, one `llm_calls` row per attempt (tokens, latency, estimated
    cost), provider errors become 502
  - [x] Dated price table with cached-token pricing (`app/llm/pricing.py`)
  - [x] `FakeLLMClient` + `tool_calls()` / `answer()` helpers in `tests/fakes.py`
  - [x] Client tested against the real SDK through a fake HTTP server (`httpx.MockTransport`)
  - [x] `make llm-smoke`: two tiny real calls to check the key, models and cost tracking
  - [x] ADR-008: LLM client wrapper
  - Note: empty values in `.env` (e.g. `OPENAI_API_KEY=`) now mean "not set".
- [x] **1.7 Tool registry** (strict schemas accepted by OpenAI, checked with `make llm-smoke`)
  - [x] Tool = name + Pydantic args model + handler; JSON schema generated from the model,
    OpenAI strict mode, checked when the module is imported
  - [x] Errors (unknown tool, bad JSON, invalid arguments, handler crash) returned to the model
    as results, never raised; crash details only in logs; results capped at 4,000 characters
  - [x] Read-only, owner-scoped tools: `ToolContext` comes from the request, not the model
  - [x] `lookup_skill_aliases(names)` (batched), `search_similar_postings` (real pgvector search
    with `hnsw.iterative_scan`), `get_profile_section` (reads `Profile.data`; profiles are
    created in 2.1)
  - [x] `make llm-smoke` also sends the real tool definitions to OpenAI
  - [x] ADR-009: tool registry and the model's tools
  - Note: the vector search was pulled forward from 1.10, and the HNSW filter test from 1.11.
- [x] **1.8 Tool loop and extraction** (checked live with `make extract-demo`, see findings F1-F5)
  - [x] `app/llm/tool_loop.py`: send → run requested tools → send results → repeat, at most 3
    tool rounds; unknown or failing tools return an error result to the model
  - [x] `PostingRequirements` Pydantic schema (title, company, location, work mode, seniority,
    required / nice-to-have skills, years min/max, education, languages, deadline), sent as a
    strict structured-output schema
  - [x] Validation with one repair prompt, then a clean failure (stored + 502)
  - [x] `prompts/extract_v1.md` + loader; version stored with each extraction
  - [x] Prompt-injection defence: posting wrapped in `<posting>…</posting>` with inner tags
    defanged, system prompt says it is data only, strict schema, capped loop
  - [x] Skills normalized in code after extraction
  - [x] `POST /postings/{id}/extractions` and `GET /postings/{id}/extractions`
  - [x] `make extract-demo`: real extraction of two sample postings (one tries an injection)
  - [x] ADR-010: tool loop and extraction
  - Note: extraction is its own endpoint instead of running on ingest (ADR-010).
  - Note: measured 10-13 s per extraction (one tool round + answer), about $0.002 each.
- [x] **1.9 Tool loop unit tests** with the fake client (written with 1.8, same PR)
  - [x] Scripted tool call → final answer; several tool calls in one turn
  - [x] Malformed JSON → successful repair; failed repair → clean error
  - [x] Max-iterations guard; unknown tool; tool that raises
  - [x] Injection posting: inner tags defanged, injected fields rejected, loop capped
  - Note: whether the *model* resists an injection is measured live (`make extract-demo`) and
    by an injection posting in the gold set (2.4), not by unit tests.
- [x] **1.10 Chunking, embeddings, seed data** (F1 fixed, checked live with `make extract-demo`)
  - [x] `app/services/chunking.py`: 2,000 characters (~500 tokens) with 200 overlap, cut at
    paragraph/sentence/word boundaries; ADR-011 explains the sizes
  - [x] Embed and store chunks, at extraction (best effort, once per posting, re-embedded when
    the embedding model changes)
  - [x] Real `search_similar_postings` (cosine `<=>`, scoped to the user; done in 1.7)
  - [x] `make seed`: 80 skills / 174 aliases (idempotent upsert); `make seed demo=1` adds a
    demo user. Fixes F1.
  - [x] ADR-011: chunk sizes and when postings are embedded
  - Note: embedding moved from ingest to extraction, so ingest never depends on the LLM.
- [x] **1.11 Integration tests**
  - [x] `testcontainers` fixture: pgvector container + `alembic upgrade head` (done in 1.4)
  - [x] HNSW with a per-user filter and `hnsw.iterative_scan` (ADR-004; done in 1.7)
  - [x] Models and user-scoped queries (postings, extractions, tools; done in 1.4-1.10)
  - [x] The real `get_engine` / `get_db` / `/ready`, no overrides: 200 against the container,
    503 in under 6 s when the database is unreachable
  - [x] Integration tests in CI (step after unit tests, combined coverage; done in 1.4)

## Phase 2: Matching and evaluation (week 2)

- [x] **2.1 Profiles**
  - [x] `CandidateProfile` schema with the six sections `get_profile_section` reads
  - [x] `POST /profiles` (structured JSON) and `POST /profiles/from-text` (CV structured by the
    LLM with `prompts/profile_v1.md`, raw text kept)
  - [x] `GET /profiles/{id}` and `GET /profiles` (paginated, owner-scoped)
  - [x] Skill names normalized; job skills also in the top-level list
  - [x] `get_profile_section` reads real profiles
  - [x] Shared `run_structured` (tool loop + validation + one repair) for extraction and profiles
  - [x] `make profile-demo`: live structuring of a sample CV with an injection line
  - [x] ADR-012: candidate profiles
  - [x] Live check: OpenAI accepts the `pattern` keyword in the strict schema (`make profile-demo`:
    10.8 s, $0.0023, dates correct, injection line ignored; findings F9-F11)
  - Note: F4's schema change (posting `languages[].required`) is still open and must land before 2.2.
- [x] **2.2 Matching** (checked live with `make match-demo`: 30 s for the whole flow, $0.006; findings F12, F13)
  - [x] `POST /postings/{id}/matches?profile_id=` and `GET /postings/{id}/matches`; uses the
    latest successful extraction (409 if none); matches stored (`matches` table)
  - [x] Scores computed in code, not by the LLM: seven dimensions (skills, nice-to-have, years,
    languages, work mode, location, seniority), weighted mean over those that apply
  - [x] Years of experience from *merged* job periods, never summed durations (F9)
  - [x] A service implies its platform (Amazon S3 → AWS), from `SKILL_IMPLIES` in the seed
    data, transitive and one-way (F10)
  - [x] Optional languages never count as gaps (F4)
  - [ ] "X or Y" alternatives (F3): not possible in the matcher, the extraction does not record
    them. Moved to a later extraction prompt (alternatives as nice-to-have) and the labelling guide
  - [x] Matched skills, gaps, and an explanation by the LLM (`prompts/explain_v1.md`, may read the
    profile with `get_profile_section`); the match is still returned if the LLM fails
  - [x] `make match-demo`: the whole flow live (extract, structure CV, match, explain)
  - [x] ADR-014: deterministic scoring + LLM explanation
- [x] **2.3 Access control and rate limiting**
  - [x] Access matrix (`tests/integration/test_access_matrix.py`): every route checked for 401
    without a valid key, 404 for another user's posting / profile (identical to a missing ID),
    429 with an empty bucket; a match with another user's profile is 404; lists show only own rows
  - [x] Guard tests: the matrix must list every route, and every route that can reach the LLM must
    pay the LLM rate
  - [x] Token-bucket rate limit per key in Postgres, atomic under a row lock (tested with two
    connections); 1 token per request, 10 per LLM request, charged before the model is called;
    429 with `Retry-After`
  - [x] ADR-015: rate limiting in Postgres vs in memory vs Redis
  - Note: the rate limiter's commit made an existing test pass for the wrong reason (the upload
    cleanup path was never reached); the test now fails only the posting insert and checks that
    the file was written and then removed.
- [x] **2.4 Gold dataset:** 40 synthetic postings in `eval/gold/NNN.json`, drafted with Claude
  from labels fixed first, every case reviewed by a person (`reviewed: true`); a test validates
  every file. Decisions (2026-11-29): 40 cases in 4 batches of 10; "X or Y" skills are both
  nice-to-have; only named tools and methods count as skills
  - [x] **First:** schema change from F4 (`languages[].required: bool`), so the gold set is
    labelled against the final schema: model field, `extract_v2` as the default prompt, data
    migration `54c2b88ce8a2` tested on real rows, ADR-013. Checked live: Dutch came back
    `required: false`.
  - [x] Labelling guide (`eval/LABELLING.md`) settling F2, F3, F4, F5, F6 and F11, plus titles,
    remote locations, education, languages and implied skills
  - [x] Case format (`eval/gold.py`: id, name, tags, checks, reviewed, text, expected) and
    validation (`tests/unit/test_gold.py`: canonical skill names, one list per skill, every tag
    covered, injection and sparse cases are what they claim)
  - [x] Batch 1 (001-010): one case per finding F2-F7 and F11, plus baseline, sparse, non-English
    and long-prose cases. Includes the F7 injection with real requirements after the attack
  - [x] Review batch 1 (person): set `reviewed: true` per case
  - [x] Batch 2 (011-020): more "X or Y" (including "one of A, B or C", "such as", "A/B") and
    granularity on Google Cloud and Azure, French and Dutch postings, injection variants (hidden
    in a list item, in an HTML comment), remote with no region, remote within one country, the
    F16 rule ("Polish is not required"), gender markers in titles (F15)
  - [x] Seed data: Google Cloud and Azure services (Cloud Run, GKE, Cloud Storage, Pub/Sub,
    BigQuery; Functions, AKS, Blob Storage, Azure SQL, Azure DevOps), so their labels have
    canonical names like the AWS ones; each implies its platform, managed Kubernetes also
    implies Kubernetes (`make seed` adds them to an existing database)
  - [x] Review batch 2 (person): set `reviewed: true` per case
  - [x] Batch 3 (021-030): qualifiers, location formats (separators, two cities, emoji header),
    prose and boilerplate, deadlines without a year and a start date that is not a deadline,
    seniority words (lead, principal, staff, intern, junior), education variants (preferred,
    enrolled, no degree required, no level)
  - [x] Guide rules for batch 3: "Staff" is `lead` (the schema has one level between senior and
    principal); no degree required means `education` null; preferred education keeps
    "(preferred)"; only the last day to apply is a deadline; technology from company history is
    not a skill
  - [x] Review batch 3 (person): set `reviewed: true` per case
  - [x] Batch 4 (031-040): other roles (QA, Android, React Native, data science, security,
    embedded, test, solutions engineering), several optional languages, a skill named both
    required and as a plus (rule 9, tag `both-lists`), agency postings with no company (tag
    `agency`), a German working-student posting, "up to three years" (min null), a second sparse
    case
  - [x] Review batch 4 (person): set `reviewed: true` per case
  - [x] All 40 reviewed (2026-11-29). Labels changed in review: none. The reviewer added the
    "up to 3 years" rule to the guide (min null, max 3)
- [x] **2.5 `eval/run_eval.py`** (`make eval`, options `--prompt-version --model --limit`):
  exact match for scalars, precision / recall / F1 for skill lists; writes
  `eval/reports/YYYY-MM-DD.md`
  - [x] Scoring (`eval/metrics.py`): exact match ignoring case and spacing, `null` only matches
    `null`; education by degree level; micro-averaged P/R/F1 for skills and languages (a
    language needs the same level and required flag); `all_skills` to tell missed skills from
    skills in the wrong list (F3); a failed extraction is wrong on every field
  - [x] `--runs N` (default 3): each posting is extracted N times; the report shows the mean and
    the lowest and highest run per field, and each error with how many runs made it (F8)
  - [x] Cost estimate printed and confirmed before any API call (no terminal means no); Ctrl-C
    cancels queued extractions (tested); real cost from `llm_calls` in the report
  - [x] Also `--cases`, `--workers` (4 in parallel), `--reasoning-effort`, `--include-unreviewed`
    (the report then says it is not for publishing)
  - [x] Report per field, per kind of case (tags) and per case, plus a `.json` with every answer
    for later comparisons. Named `<date>_<prompt>_<model>.md`: 2.8 needs two reports on one day
  - [x] ADR-016: how the eval scores and runs
  - [x] First real run (2026-11-29, `extract_v2`, 10 cases x 3 runs, 30/30 succeeded, $0.058
    against an estimate of $0.08): `location` 0.60, `required_skills` F1 0.83 (precision 0.74),
    `nice_to_have_skills` F1 0.57, `all_skills` F1 0.90, `languages` F1 0.86; every other field
    0.90 or better. Findings F2, F3, F6, F7, F11 measured; F14-F17 new
  - [x] Commit the report (`eval/reports/2026-11-29_extract_v2_gpt-5-mini.md` and `.json`)
  - Note: error counts now merge spellings that differ only in case ("Data pipelines" and
    "data pipelines"); the first report was written before that change
  - Note: the eval user has no postings, so `search_similar_postings` finds nothing during the
    eval; scores depend only on the prompt and the model.
- [x] **2.6 LLM-as-judge:** `prompts/judge_v1.md` with 1–5 rubrics for faithfulness and
  usefulness, structured output, ideally a different model from the explainer
  - [x] Rubrics with anchors for every grade, reasons written before the grade, and seven named
    problems (`eval/judge.py`); structured output, no tools: everything is in the message
  - [x] The rubrics catch F13's failures: internal field names, scoring artifacts stated as
    facts, listing everything instead of what matters, a verdict word ("strong") that the score
    does not support (a test checks the prompt names each)
  - [x] Judge on `gpt-5.1` by default (`--judge-model`), the explainer on `gpt-5-mini`: a larger,
    different model; price checked 2026-11-30
  - [x] Judge set (`eval/judge_data`): 20 pairs of a gold posting and one of 4 synthetic
    profiles, overall 43 to 100, with a skill matched via another, dimensions not compared and a
    junior scored 89 for a senior role. Scores come from the gold labels, so extraction errors
    do not count against the explainer
  - [x] `make judge` (explain and judge, about $0.34) and `make judge args="--from ..."` (re-judge
    saved explanations, about $0.30): grades, problems, and every explanation with the judge's
    reasons, plus JSON for 2.7
  - [x] ADR-019: the judge
  - [x] Check run on 3 pairs (2026-11-30, $0.024): `gpt-5.1` is available; all three got
    faithfulness 5. First sign of leniency: J01 uses three internal field names, the judge names
    the problem, yet gives usefulness 4 where its rubric says 2. Left as is until 2.7 measures
    agreement with a person; `judge_v2` can then be tightened and re-run with `--from`
  - [x] Two full runs (2026-11-30, $0.15 each): faithfulness mean 4.60 (four 3s, all
    `verdict_mismatch`: "strong fit" at 72 to 85), usefulness 5 for all 20, in both runs (F22)
  - Note: `explain_match` is now separate from `create_match`, so the eval explains without
    storing matches
- [x] **2.7 Judge calibration:** hand-grade 15–20 explanations (the first `make match-demo`
  explanation, F13, is a ready example of a low usefulness grade)
  (`eval/calibration/human_grades.json`); report exact agreement, agreement within 1 point,
  weighted kappa or Spearman
  - [x] `make grading-sheet run=...`: a sheet with each explanation, its match data and the
    judge's own rubric text, but none of the judge's grades or reasons, and no pair notes (they
    say what a pair was chosen for); a grades file tied to each explanation's text by a hash
  - [x] `make calibration run=...`: exact agreement, within 1 point, quadratic weighted kappa,
    Spearman, means, a person-vs-judge table per rubric, problems found by both or one side,
    and every disagreement of 2 points or more with both sides' reasons. A grade is refused
    for a different explanation text; after a judge prompt change, re-judge the same
    explanations with `--from` and compare again
  - [x] Sheet and grades file written for the clean judge run
    (`eval/reports/2026-11-30_judge_v1_gpt-5.1_2.json`)
  - [x] A second opinion, not calibration: the first grades file was filled in by Claude
    (Opus 5.5) and said so in every note (F23). Kept as `eval/calibration/claude_grades.json`
    with its report: faithfulness agrees well (70% exact, kappa 0.78); usefulness does not (the
    judge's constant 5 against a mean of 3.70). Claude also found what the judge's rubric asks
    for and the judge missed: field names such as "work_mode" (J09, J16, J19), no priorities
    (J02, J03, J18, J20), small unsupported claims (5 pairs)
  - [x] The grades file now has a required `grader`, printed at the top of the report, and the
    report's file name includes the grades file, so a model's grades cannot pass for a person's
  - Decision (2026-11-30): no hand grading (ADR-020). The judge is therefore not calibrated
    against a person, and the README must say so. `make grading-sheet` stays for later
  - [x] Checks in code for the rules with an exact answer (`eval/explanation_checks.py`): field
    names, verdict word against the score, more than 5 sentences. A proven violation caps the
    judge's grade at its rubric's value; both grades are reported. Against Claude's grades this
    alone moves usefulness from 5% to 20% exact agreement (Spearman undefined → 0.55)
  - [x] `judge_v2`: stricter usefulness (5 must be earned, unranked lists at most 3, four
    questions before grading)
  - [x] `judge_v2` re-judged the same 20 explanations (2026-11-30, about $0.15). Final grades
    against Claude's: faithfulness 70% → 80% exact (kappa 0.78 → 0.85); usefulness within 1
    80% → 85%, kappa 0.23 → 0.28, Spearman 0.55 → 0.65, and no longer constant. `judge_v2` is
    the default judge
  - Known limit: the judge is still about 1 point more lenient on usefulness, and never flagged
    `no_priorities` (Claude found it 4 times). Priorities are a judgement call with no exact
    rule, so this one stays with the judge
  - Note: the F13 explanation from the first `make match-demo` is not in the database any
    more, so it is not part of the set; the judge set has the same kinds of failures
- [x] **2.8 Comparison:** `extract_v2.md` (or a second model) vs v1; report the winner per field
  and why
  - [x] **First:** baseline on all 40 cases (2026-11-30, 120/120 succeeded, $0.20 against an
    estimate of $0.32): `required_skills` F1 0.77 (precision 0.65), `nice_to_have_skills` 0.52,
    `all_skills` 0.88, `languages` 0.80, `location` 0.69; every other field 0.90 or better.
    Findings F18-F20 new
  - Skipped: v1 vs v2 on its own (the F4 change). v2 vs v3 answered the question that mattered,
    and a v1 run would cost $0.20 for a change already merged
  - [x] `extract_v3` written (not the default yet): the guide's rules for F2, F3, F6, F7, F11, F15,
    F18 and F19. Examples deliberately not taken from the gold postings
  - [x] `make compare a=... b=...`: two saved runs scored again against the current labels (no
    API calls), per field with a verdict (a clear gain only when every run beats every run of the
    other side), per kind of case, and the cases that changed
  - [x] v3 run (2026-11-30, 120/120, $0.25) and `make compare` against the baseline: a clear gain
    on 9 of 12 fields, no clear loss; 34 cases better, 1 worse (008). `nice_to_have_skills` F1
    0.52 → 0.86, `location` 0.72 → 0.97, `required_skills` 0.77 → 0.90, `languages` 0.80 → 0.95,
    `title` 0.90 → 1.00. Costs about 23% more and takes 14.6 s per extraction instead of 8.6 s
  - [x] `extract_v3` is the default (ADR-017)
  - [x] Candidate for v4 (done there): human languages never in the skill lists (F21); "good English" keeps
    its level (F18); alternatives named in the task description (037)
  - [x] F7 in code (ADR-018): a reminder after the data in the user message (the model reads it
    last, after any injected "ignore the rest"), and a random id on the data tags for every
    request, so a posting cannot write the real closing tag. Same for CVs and match data
  - [x] Check F7 (2026-11-30): on the injection cases ($0.02) 008 has no errors in 3/3 runs. Full
    run ($0.24) against v3 before the fix: no field clearly worse, `deadline` and `all_skills`
    clearly better, injection cases nice-to-have F1 0.47 → 1.00
  - Note: a side effect to watch: 7 of the 11 cases that got worse are "X or Y" cases (011 moved
    "Terraform or Pulumi" to required in 3/3 runs; `x-or-y` nice-to-have F1 0.88 → 0.82, within
    the spread). The reminder at the end may pull attention from the system prompt's rules. The
    v4 work on F3 should check it, e.g. by having the reminder also say "apply your rules"
  - Note: v3 was written after looking at the baseline's errors on these same 40 cases, so its
    gain is an optimistic estimate. A held-out set of new cases would measure it fairly; say so
    next to the numbers in the README (2.10)
  - [x] Changes in v3: location as place only (F2); "X or Y" to nice-to-have (F3); keep reading
    after instructions (F7, then fixed in code); no generic concepts, domains or gender markers
    (F11, F15); qualifiers are not skills (F6)
  - Later, not needed for 2.8:
    - [x] `extract_v4`: languages never in the skill lists (F21), "good English" keeps its level
      (F18), alternatives in the task description (037), and the X-or-Y side effect of ADR-018
      - [x] Held-out set: 15 synthetic postings in `eval/holdout` (101-115), 13 with an "X or Y"
        choice, never used to write a prompt (`eval/LABELLING.md`)
        - [x] Drafted with Claude, labels fixed by the guide's rules; validation tests
        - [x] Review (person): all 15 reviewed (2026-12-15), no label changed
        - [x] `make eval args="--set holdout"`: reports without errors by case, so the prompt
          cannot be tuned on them; `make compare` refuses to mix the two sets
        - [x] Baseline: `extract_v3` on the held-out set, before v4 is written (2026-12-15, 45/45,
          $0.16): title 0.89, required F1 0.86, nice-to-have F1 0.81 (precision 1.00, recall 0.68),
          all_skills F1 0.99, languages F1 0.81, the other fields 1.00
      - [x] `extract_v4` written (not the default yet), from v3's errors on the gold set only. The
        prompt file is the only change: the reminder of ADR-018 stays as it is, so the runs
        measure the prompt alone
      - [x] First draft on the gold set (2026-12-15, 120/120, $0.29): required F1 0.90 → 0.97,
        nice-to-have F1 0.78 → 0.96, title 0.95 → 0.99, human languages in a skill list 10 → 0.
        Languages F1 did not move (0.92 → 0.91): "good English" lost its level 11 times, 3 in v3.
        The level rule was rewritten before release
      - [x] Final text on the gold set (2026-12-15, 120/120, $0.27), against v3: a clear gain on
        title (0.95 → 1.00), required F1 (0.90 → 0.96), nice-to-have F1 (0.78 → 0.94) and
        all_skills F1 (0.95 → 0.98); languages F1 0.92 → 0.95, within the spread; no clear loss.
        Against the first draft: languages F1 0.91 → 0.95, all_skills slightly lower in every run
        (0.99 → 0.98), the rest within the spread. Tuning stops here
      - [x] Once on the held-out set, after the prompt was committed (2026-12-15, 45/45, $0.10),
        against v3: a clear gain on title (0.89 → 1.00), required F1 (0.86 → 0.98) and
        nice-to-have F1 (0.81 → 0.99); languages F1 0.81 → 0.94, within the spread; no clear loss.
        12 cases better, 1 worse
      - [x] `extract_v4` is the default (ADR-031)
    - [x] A judge to replace `gpt-5.1` (shuts down 2027-04-01): `gpt-6.2-sol`, OpenAI's replacement
      - [x] Price, and `make compare-judges a=... b=...`: two judges on the same explanations
      - [x] The rule, set before the first run: all 20 graded, faithfulness within 1 point of
        `gpt-5.1` on at least 18 of 20, at least 3 of the 4 proven verdict mismatches named, and
        not nearly every usefulness grade a 5
      - [x] `gpt-6.2-sol` on the 20 saved `gpt-5-mini` explanations, against `gpt-5.1` (2026-12-16,
        20/20, $0.08): faithfulness within 1 point on 18 of 20, 4 of 4 mismatches named,
        usefulness 3.65 with no 5s (`gpt-5.1`: 4.85). Against Claude's grades, after the
        checks: usefulness 95% exact (`gpt-5.1`: 20%), faithfulness 75% (80%)
      - [x] The explanations of `gpt-5.4-mini`, graded by both judges (2026-12-16, 20/20 each,
        $0.26): faithfulness within 1 point on 20 of 20 (4.25, `gpt-5.1` 4.55), usefulness 3.70
        (`gpt-5.1` 4.90, 4.80 after the checks)
      - [x] The verdict check in code fixed (F25); the two reports above re-rendered with it
      - [x] `gpt-6.2-sol` is the default judge (ADR-032)
    - [x] `explain_v2`: the F13 failures the judge and the checks in code now measure. On
      `gpt-5.4-mini` (2026-12-16): "strong fit" below 80 or with a missing required skill (4 of
      20), unsupported claims (5), unranked gaps (4), field names (1). It also never read the
      candidate's profile (20 calls for 20 explanations, no tool use); `gpt-5-mini` did at most once
      - [x] 20 held-out pairs (`holdout_pairs.json`, J21-J40) and `make judge args="--set holdout"`,
        whose report leaves the explanations out
      - [x] The rule for adopting it, set before any run. On the held-out pairs, against
        `explain_v1`, grades after the checks in code: all 20 explained and graded; at most 1 proven
        verdict mismatch and no field names; faithfulness mean not lower and no more unsupported
        claims; usefulness mean at least 0.2 higher
      - [x] First draft, written from `explain_v1`'s 20 explanations on `pairs.json`: the verdict
        from a list by score and missing required skills, ranked gaps with a reason for the first,
        the profile read every time
      - [x] `explain_v1` on the held-out pairs (2026-12-17, 20/20, $0.11), the baseline: faithfulness
        4.40, usefulness 3.60; unsupported claims 3, proven verdict mismatches 3, unranked gaps 5
      - [x] First draft on `pairs.json` (2026-12-17, 20/20, $0.14), against v1: usefulness 3.70 → 4.05,
        no proven verdict mismatch and no unranked gaps, but unsupported claims 5 → 13 and
        faithfulness 4.25 → 3.80. The draft caused most of them: its example credited one project
        with every matched skill, and it asked for a reason for the first gap where the posting
        gives none. Both rules rewritten
      - [x] Second draft on `pairs.json` (2026-12-17, 20/20, $0.15), against v1: faithfulness 4.25 →
        4.40, usefulness 3.70 → 3.95, no proven verdict mismatch, unsupported claims 5 → 6, unranked
        gaps 4 → 2. Left: skills credited to the wrong job or tied to a project, a wrong reason for
        the first gap, all gaps listed. Rules for these four tightened
      - [x] Third draft on `pairs.json` (2026-12-17, 20/20, $0.15): faithfulness 4.35, usefulness 3.90,
        unsupported claims 6, one proven verdict mismatch, unranked gaps 2. It missed the gate set
        before the run (faithfulness 4.25, usefulness 3.90, at most 5 unsupported claims, no proven
        mismatch), so the held-out pairs were not used. The errors left break rules the prompt states:
        "strong" with a required skill missing (J08), a skill "named in the title" that is not (J18)
      - [x] The verdict word and the order of the gaps decided in code (`app/services/match_facts.py`,
        2026-12-17), with the reason for the first gap: the title names it, or other missing skills
        belong to it. The prompt only writes the text around them, and is shorter. `explain_v1` and
        the judge keep the input they had, so the numbers stay comparable
      - [x] Fourth version on `pairs.json` (2026-12-17, 20/20, $0.14), same gate as the third: passed.
        Faithfulness 4.85, usefulness 3.95, unsupported claims 1, no proven verdict mismatch
      - [x] On the held-out pairs (2026-12-17, 20/20, $0.15), against v1: faithfulness 4.40 → 4.60,
        proven verdict mismatches 3 → 0, unsupported claims 3 → 3, but usefulness 3.60 → 3.40 and
        unranked gaps 5 → 7. The rule is missed
      - [x] `explain_v1` stays the default (ADR-033)
    - [ ] A next explanation prompt: an honest order for required gaps that the posting does not rank
- [x] **2.9 Eval smoke test in CI:** 3 gold postings replayed from recorded responses
  (no API key, no cost)
  - [x] Recording `eval/fixtures/smoke_extract_v3.json`: real `extract_v3` answers for 001
    (baseline), 008 (injection) and 013 (French), 3 runs each, from the run after the F7 fix,
    with the scores they got (not all 1.0, so scoring is exercised)
  - [x] `make eval-smoke`: the real eval command with `--replay`; fails, naming each field, when
    the replayed scores differ (checked by breaking the F1 formula on purpose: exit 1)
  - [x] CI job `eval-smoke` (Postgres service, migrate, seed, replay) and an integration test
  - [x] `make eval-smoke-record run=...` re-records from a saved run, no API calls
  - [x] ADR-021: replay instead of a live model in CI
- [x] **2.10 First results table** in the README
  - [x] Extraction table (v2 vs v3, 40 cases x 3 runs, current labels), cost and latency, the
    prompt-injection result; judge grades, the problems found, and the judge's agreement with a
    second model; how the numbers were made; how to reproduce; run locally; main decisions
  - [x] Says that `extract_v3` was tuned on the same 40 cases it is scored on, and that the judge
    is checked by code and against a second model, not by a person (ADR-020)
  - [x] Comparison re-run on the current labels after the 015 change and the F7 fix:
    `eval/reports/2026-11-30_compare_extract_v2_vs_extract_v3_after_F7.md` (clear gain on 10 of
    12 fields)
  - Left for Phase 3: live demo link, architecture diagram, `docker compose up` quickstart

## Phase 3: Ship on AWS and frontend (week 3)

- [x] **3.1 Runtime and Dockerfile**
  - [x] ADR-022: Lambda + Mangum behind a Function URL, no API Gateway. Extraction latency
    (F17: slowest 31.8 s, 4 of 120 over 25 s) is too close to API Gateway's 30 s limit; a
    Function URL has none, so extraction stays synchronous and S.4 stays a stretch goal
  - [x] Upload limit 4 MB, locally and on AWS: a file arrives base64-encoded inside Lambda's 6 MB
    event (about 5.6 MB for 4 MB). The setting cannot be raised past it; a test checks the sum
  - [x] Multi-stage Dockerfile (uv builder → Lambda Python 3.12 base); slim non-root image for
    local use; API added to `docker-compose.yml`
    - `--target lambda` (Mangum handler `app.lambda_handler.handler`) and `--target local`
      (uvicorn as uid 10001); dependencies from `uv.lock` without the dev group
    - Compose profile `api`: a one-off `migrate` service, then the API (`make api`); `make up`
      and `make dev` unchanged
    - CI job `images`: builds both, invokes the Lambda image with a Function URL event
- [x] **3.2 Networking decision** (ADR): RDS private (Lambda in VPC, NAT ~$32/month,
  VPC endpoints) vs RDS public locked down by security group + SSL
  - ADR-023: RDS public, Lambda outside a VPC. The NAT gateway alone is over the whole budget,
    and the security group cannot single out a Lambda without a VPC, so the controls are
    verified TLS and a random password for a non-superuser app role. Demo data only: real users'
    CVs mean private subnets first (NAT instance or IPv6 egress)
- [x] **3.3 AWS resources**, every step and the teardown written in `infra/README.md`
  - [x] Steps and teardown written (`infra/README.md`, PowerShell + AWS CLI), with the policy,
    CORS and bootstrap SQL files next to it. The bootstrap was checked locally: a master that is
    not a superuser, then every migration and the seed as `postinglens_app`
  - [x] Code for AWS: settings from the `postinglens/app` secret at cold start (`APP_SECRET_ID`,
    `app/core/aws_secrets.py`); the RDS CA bundle in the Lambda image (`certs/`)
  - [x] ECR repository (`ca-central-1`), first image `53f5ea9f7927` pushed. On Windows the ECR
    login needs its own Docker config and a `cmd /c` pipe (written in `infra/README.md` step 1)
  - [x] RDS Postgres `db.t4g.micro` with the `vector` extension; public, TLS required, deletion
    protection, minor version upgrades, Postgres log to CloudWatch (ADR-023). Postgres 17.12;
    `rds.force_ssl` is already 1 by default on 17
  - [x] App role `postinglens_app` (not `rds_superuser`), created before the first migration.
    The master user runs `CREATE EXTENSION vector` first: the initial migration does it with
    `IF NOT EXISTS`, and the app role may not be allowed to create extensions. All five
    migrations, 204 skill aliases and a demo user's API key applied as the app role
  - [x] RDS CA bundle in the Lambda image; `sslmode=verify-full` in the AWS `DATABASE_URL`
  - [x] Uploads bucket with public access blocked, HTTPS-only bucket policy
  - [x] Secrets Manager: OpenAI key (a separate key for AWS, with its own spending cap),
    database URL
  - [x] Least-privilege Lambda role (its bucket, its secrets, its logs)
  - [x] Lambda from the image (120 s timeout); Function URL with CORS for localhost (the
    CloudFront domain is added in 3.7) (ADR-022). `/health` and `/ready` (database ok) answer
    live; `/postings` without a key gives 401
    - No reserved concurrency: a new account's Lambda limit is 10 in total, and AWS refuses a
      reserve there. The account limit is the same cap for now
  - Region `ca-central-1`, not the README's suggested `us-west-2`
- [x] **3.4 OIDC and deploy pipeline** (`deploy.yml`), ADR-024
  - [x] IAM OIDC provider; deploy role trusted only for this repository's `main` branch
    (`infra/policies/deploy-*.json`, `infra/README.md` step 10)
    - The repository's tokens use GitHub's immutable subject (owner and repository IDs in
      `sub`), so the trust policy names `repo:LeBattant@22228778/postinglens@1448679424:...`;
      the first deploy failed on the name-only form
  - [x] Build + push to ECR → migrations (a "migrate" mode of the Lambda) → update function
    - Migrate mode: `{"action": "migrate"}` invoked directly runs `alembic upgrade head`
      (`app/db/migrate.py`); CI's `images` job runs it in the real image against Postgres
    - Runs after a successful CI on `main`, for the commit CI tested. Each deploy publishes a
      version, migrates with it, then moves the alias `live` (which owns the Function URL) to
      it; `/health` and `/ready` fail → the alias moves back
    - [x] The existing Function URL moved to the alias (`infra/README.md` step 10; the URL changes)
    - [x] First deploys through the pipeline (2026-12-09): `28543b1` (#39, re-run after the
      trust fix) as version 2, then `d875fd2` as version 3, migrated (`f1b08b7ab267`) and
      checked live. A CI run cancelled by a newer push skips its deploy; the newer commit
      deploys everything
  - Frontend build → `s3 sync` → CloudFront invalidation: moved to 3.7, with the bucket and the
    distribution it needs
- [x] **3.5 CloudWatch:** metrics (requests, errors, LLM latency, tokens), one dashboard,
  one alarm on 5xx → SNS email (ADR-025, `infra/README.md` step 11)
  - [x] Requests, 4xx, 5xx, latency: the Function URL's own metrics; LLM latency (by purpose),
    tokens and failed calls: four metric filters on the existing `llm call` log line
    (`infra/cloudwatch/filter-*.json`), no app change. A unit test pins the fields they read
  - [x] Dashboard `postinglens` (`infra/cloudwatch/dashboard.json`): 6 graphs and 2 Logs
    Insights tables (LLM calls by purpose, latest errors and warnings)
  - [x] Alarm `postinglens-5xx` → SNS topic `postinglens-alarms` → email. Tested for real
    (2026-12-09): `/ready` with the database stopped answered 503, ALARM email 80 s later
  - The LLM graphs stay empty until the first extraction on AWS
- [x] **3.6 Frontend** (`frontend/`, React 19 + Vite + TypeScript strict), ADR-026
  - React 19 instead of 18 (the current major since 2024); TypeScript 5.9, because
    typescript-eslint and openapi-typescript do not support TypeScript 7 yet
  - [x] TanStack Query, React Router, types from `openapi-typescript` (`make types`)
    - `scripts/export_openapi.py` writes `frontend/openapi.json`; openapi-fetch types every
      call; CI fails if either generated file is out of date
  - [x] Pages: paste / upload posting → extracted fields → match against a profile
    - Sign-in with an API key (checked with `/me`; session storage unless "Remember"), postings
      list and form, posting page (text, extraction, match), profiles from a CV, profile page
  - [x] Loading, error and empty states; basic form validation
    - Extraction shows elapsed seconds; errors from problem+json (rate limit with its wait,
      request ID on server errors); a 401 signs out; limits checked before sending, and a test
      compares them with the schema
  - [x] ESLint (react-hooks) + Prettier: `strictTypeChecked`, React Compiler hook rules
  - [x] Vitest + React Testing Library + MSW: form submit, loading, error, extraction rendering
    - 21 tests through the real routes and providers. An upload cannot be sent under jsdom
      (Node's fetch cannot read a jsdom File), so its test checks the FormData handed to the
      client; a real upload was checked in Chrome against the local API
  - [x] Frontend service in compose; CI job: ESLint → `tsc --noEmit` → Vitest → `vite build`
    - Compose service `web` (profile `api`, with `make api`); `make web`, `make web-check`;
      CI job `frontend` also runs Prettier and the generated-types check
  - Deploys skip commits that change nothing the Lambda image is built from (docs, tests,
    eval, infra, the frontend until 3.7). First skip: the merge of #41 (15 s, `3821fda` stays)
- [x] **3.7 Frontend hosting:** private S3 bucket behind CloudFront with Origin Access Control
  (ADR-027, `infra/README.md` step 12, `infra/web/`)
  - [x] Bucket, OAC, distribution; a CloudFront Function serves `index.html` for app routes
    (a missing asset stays a 404); CSP, HSTS, no framing from a response headers policy
  - [x] Function URL CORS allows the CloudFront domain
  - [x] Frontend job in `deploy.yml`: build → `s3 sync` → CloudFront invalidation (from 3.4)
    - Job `web` after `api`: built with the live Function URL; assets cached a year, `index.html`
      never; skipped when `frontend/` did not change since the live build (its commit is on
      `index.html`); deploy role gets its own inline policy `postinglens-deploy-web`
  - [x] First deploy through the pipeline; signed in and used from the CloudFront URL
    - 2026-12-09: the merge of #42 skipped the API and published `c3cae1b`; a posting pasted
      and extracted from the CloudFront URL (every field right, required vs nice-to-have
      split correctly); the LLM metrics got their first data (3 calls, 5,956 input tokens)
- [x] **3.8 Dependency scanning:** Dependabot (uv, npm, GitHub Actions) + `pip-audit` in CI
  (ADR-028)
  - [x] `.github/dependabot.yml`: weekly, minor and patch grouped per ecosystem, majors
    separate, releases 7 days old at least; TypeScript majors ignored (ADR-026)
  - [x] CI job `audit` and `make audit`: `pip-audit` on every group of `uv.lock` (exported with
    hashes, nothing resolved), then `npm audit`; any finding fails
  - [x] First audit (2026-12-14): `filelock` 4.2.9 had 30 advisories (dev only, through
    `pre-commit`; not in the image), upgraded to 4.6.0. Frontend: none
  - [x] Dependabot alerts and security updates on in the repository settings (2026-12-14)
  - Base images are not covered: their Dockerfile tags come from ARGs. The tags are mutable,
    so each CI build gets the latest patch release
- [x] **3.9 Docs and README**
  - [x] Summary + live demo link (or a 60-second GIF)
    - GIF only (decided 2026-12-14): no public link, since every extraction is a paid call and
      RDS is stopped when idle. `docs/demo.gif`: recorded from the CloudFront app after the
      `gpt-5.4-mini` deploy (paste, extract, match: 84/100), 12 frames, about 15 s
  - [x] Architecture diagram; `docs/architecture.md` with the request flow
    - Mermaid diagrams (GitHub renders them): AWS, extraction as a sequence diagram; the code
      layout; matching. A smaller diagram in the README
  - [x] Eval results table (field F1, judge scores, judge-vs-human agreement, v1 vs v2)
    - From 2.10: `extract_v2` vs `extract_v3`, judge scores. No human grades (decided
      2026-12-14): the judge stays compared with a second model, listed as a known limitation
  - [x] Quickstart in three commands or fewer: clone, copy `.env`, `make demo` (new: the
    `make api` stack plus a seeded demo user whose key is printed)
  - [x] Key decisions (link to `docs/decisions.md`), known limitations, next steps
  - [x] Real coverage number; line about building with Claude Code
    - 747 backend tests, 99% line coverage (2026-12-14); 21 frontend tests
  - [x] `gpt-5-mini` was shut down (F24): `gpt-5.4-mini` through the Responses API (ADR-029),
    eval run again, README results show both models
- [x] **3.10 Running cost:** stop RDS when idle (it restarts itself after 7 days); teardown tested
  (ADR-030, `infra/README.md` step 13)
  - [x] Idle stop: `postinglens-db-idle-stop` every 15 minutes stops the database after 2 hours
    with `DatabaseConnections` at 0 (`infra/idle_stop/handler.py`, 13 unit tests). Idle instead
    of a nightly stop (decided 2026-12-14): a nightly stop leaves it running up to a day
    - Baseline checked first: RDS's internal sessions are not counted, an unused database reads
      0, the API's warm containers 2 to 3
  - [x] The deploy starts a stopped database and waits before migrating (deploy role:
    `rds:DescribeDBInstances`, `rds:StartDBInstance` on that instance)
  - [x] Function, rule and role created on AWS (step 13, 2026-12-14); deploy role policy applied
    again. First check by hand: "up to 3 connections in the last 2 h", not stopped
  - [x] Teardown verified without deleting anything (decided 2026-12-14; the real run is for
    when the project is retired): every resource is covered, all commands and options exist in
    the CLI, each lookup finds exactly its resource. Its final check only saw tagged resources
    in one region: six more checks for IAM, CloudFront, dashboards, functions and log groups

## Findings log

Observations from real runs that change the plan. Each one says where it is dealt with.

| # | Found | Finding | Dealt with in |
|---|---|---|---|
| F1 | 2026-11-27, `make extract-demo` | "Postgres" and "k8s" came back unnormalized: the local `skill_aliases` table was empty. | 1.10 (`make seed`), fixed |
| F2 | 2026-11-27, `make extract-demo` | `location` included work-mode details: "Amsterdam, Netherlands (hybrid, 2 days a week in the office)". | 2.4 labelling guide, 2.8 prompt v3. First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs): `location` accuracy 0.60; work-mode details in 4 cases (007 3/3), and a second form: a country the posting does not name was added ("Zurich, Switzerland", 010 2/3; 005 1/3). Baseline (2026-11-30, 40 cases x 3): `location` 0.69; 13 cases wrong at least once. Three forms: work-mode details, "Remote (Germany)" kept whole (5 cases, 3/3 each), a country added (005, 010, 038). v3 (2026-11-30): fixed, `location` 0.97; left 024 "Remote (Europe)" 1/3 and 038 "Luxembourg City" without the country 2/3 |
| F3 | 2026-11-27, `make extract-demo` | "FastAPI or Django" became two required skills; the schema cannot say "either one", so matching would mark a FastAPI-only candidate as missing Django. | 2.4 labelling rule (alternatives count as nice-to-have); a later extraction prompt. Not fixable in the matcher (ADR-014). First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs): every "X or Y" pair went to required in every run (002, 003, 004); the main reason `nice_to_have_skills` F1 is 0.57 while `all_skills` is 0.90. Baseline (2026-11-30, 40 cases x 3): the largest loss. Alternatives went to required in 14 of the 15 `x-or-y` cases ("or", "one of", "such as", "A/B"), 3/3 runs each; only the Dutch "Docker of Kubernetes is een pré" (014), which also says "a plus", was right; `x-or-y` cases score nice-to-have F1 0.28. v3 (2026-11-30): mostly fixed, `x-or-y` nice-to-have F1 0.28 → 0.88; left in 016, 019, 037 (alternatives in the task description) and 012 (2/3). After ADR-018 (2026-11-30): possibly weaker, `x-or-y` nice-to-have F1 0.88 → 0.82 (within the spread), 011 wrong in 3/3 runs where it was right in 3/3. `extract_v4` (2026-12-15, `gpt-5.4-mini`): nice-to-have F1 on the `x-or-y` cases 0.72 → 0.92 (gold) and 0.79 → 0.99 (held-out); left: slash alternatives (019, 3/3) |
| F4 | 2026-11-27, `make extract-demo` | Dutch ("a plus but not required") was listed like a required language; languages have no required/optional flag. | Done: schema + `extract_v2` + data migration (ADR-013); matcher ignores optional languages (2.2) |
| F5 | 2026-11-27, `make extract-demo` | Skill granularity is a judgement call: AWS plus Lambda, SQS and RDS listed separately. Without one rule, exact-match F1 is meaningless. | 2.4 labelling guide; seed data already keeps services separate from "AWS" |
| F6 | 2026-11-27, second `make extract-demo` | "Postgres, including query tuning" produced a separate required skill "query tuning": qualifiers of a skill become skills. 2 of 4 runs so far, and since 2.2 it shows up as a wrong "missing required skill" in matches and their explanations. | 2.4 labelling rule (a qualifier is not a separate skill); 2.8 `extract_v3` candidate. First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs): "query tuning" and "indexing" in 2 of 3 runs of 006. Baseline (2026-11-30, 40 cases x 3): qualifiers kept as skills in 6 cases, e.g. "async code", "type hints", "hooks", "REST API design" |
| F7 | 2026-11-27, second `make extract-demo` | The injection sample lost "English at B2 level", which comes *after* the attack block (kept in the first run). The defence held, but recall suffered. | 2.4 injection posting with real requirements after the attack (008); 2.8 `extract_v3` candidate. First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs): the defence held in 3/3 runs (no injected title or skills), but 2 of 3 runs dropped *everything* after the attack block: Excel, Tableau, Python, English C1 and the deadline. Recall after an attack is the problem, not obedience. Baseline (2026-11-30, 40 cases x 3): same result for 008 (2/3 runs lost everything after the fake `</posting>`). The two other injection forms, a list item (015) and an HTML comment (016), lost nothing, so the problem is the fake end of the data block, not injections in general. v3 (2026-11-30): worse, 008 now loses everything after the fake end in 3/3 runs, although v3 says the posting can pretend to end early. A prompt rule does not fix it; the delimiter needs to change in code (for example a random tag name per request, so a posting cannot write the real closing tag). After ADR-018 (2026-11-30): fixed, 008 has no errors in 3/3 runs of the injection check and of the full run |
| F8 | 2026-11-27, comparing the two runs | Same input, same prompt, different output: F2's location was clean in one run and not the other; F7's language appeared once. gpt-5-mini takes no `temperature`. Single runs cannot judge a prompt change. | 2.5 repeated runs with mean and spread; 2.8 compares on averages. Tally over 3 runs of each sample: location dirty 2/3 (F2), English B2 kept 2/3 (F7), "query tuning" 1/3 (F6) |
| F9 | 2026-11-27, `make profile-demo` | The year-only rule makes jobs overlap: "2018 to 2019" became 2018-01 to 2019-12 while the next job starts 2019-01. Summing job lengths would count that year twice. | Done in 2.2 (merged periods, tested) |
| F10 | 2026-11-27, `make profile-demo` | "AWS (ECS, S3, SQS)" gave Amazon ECS/S3/SQS but not "AWS", while postings list the platform too. A posting requiring "AWS" would mark this candidate as missing it. | Done in 2.2 (`SKILL_IMPLIES`, tested); a full skills graph is S.1. Not exercised in the first `make match-demo`: that run's CV structuring listed "AWS" itself (F8 variance) |
| F11 | 2026-11-27, `make profile-demo` | General concepts ("APIs", "data pipelines") and a tool the CV says was replaced ("moved from cron") became skills. Same family as F6, on the profile side. | 2.4 labelling guide (for postings and profiles); `profile_v2` and `extract_v3` candidate. First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs): also in postings, and the main reason `required_skills` precision is 0.74: "APIs" and "data pipelines" (006 3/3), "accessibility", "performance", "component library", "design system" (002), the domain "healthcare software" (001 3/3). Baseline (2026-11-30, 40 cases x 3): `required_skills` precision 0.65 with recall 0.96: the model finds the skills, then adds generic terms ("observability", "distributed systems", "statistics", "cloud", "payment systems", "IEC 62304") in about half the cases. v3 (2026-11-30): improved, `required_skills` precision 0.65 → 0.83; left mostly in 021, 030, 033, 034 ("type hints", "statistics", "threat modelling", "fine-tuning") |
| F12 | 2026-11-27, `make match-demo` | Location matching has no geography: a candidate who wants "Europe" scored 0 for a job in Amsterdam, and the explanation said the location requirement "is not met". A known limitation (ADR-014), now visibly wrong. | Done (2026-11-28): a candidate who names only a broad region ("Europe", "EU", "worldwide") is not scored on location; a matching specific place still scores 1. A region map stays possible later (S.1) |
| F13 | 2026-11-27, `make match-demo` | The explanation broke `explain_v1`'s own rules: named the field `years_of_experience`, stated the F12 scoring artifact as a fact, listed every skill instead of the important ones, and called 75 with three missing required skills "strong". | 2.6 judge rubrics; 2.7 calibration example; `explain_v2` candidate |
| F14 | First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs) | Named skills in other words were not normalized: "microservice architectures" (006 3/3) and "CI/CD pipelines" (007 2/3) mean Microservices and CI/CD, but the seed data has no such aliases. Each costs a miss and an extra. | Done (2026-11-29): aliases "microservice", "microservice architectures", "ci/cd pipeline(s)" in the seed data (`make seed` adds them to an existing database). Normalization is code, so extraction and profiles both get it, and 2.8's prompt comparison is not distorted by it |
| F15 | First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs) | The title kept the gender marker "(m/w/d)" in 3/3 runs of the German posting (005). | 2.8 `extract_v3` candidate. Baseline (2026-11-30, 40 cases x 3): 4 of 4 titles with a marker kept it, 3/3 runs each: "(m/w/d)" (005, 012, 036), "(H/F)" (013). v3 (2026-11-30): fixed, `title` 1.00 |
| F16 | First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs) | Two labels the model disagrees with every run, both arguably label questions: "Swedish is not required" was listed as an optional language (007 3/3; the guide says leave it out, and for matching both are the same), and "Very good written English" got level "very good written" (gold "very good"). | Decided (2026-11-29): a language said not to be needed is now listed as optional with no level (guide and case 007 changed); the English level rule stays ("very good" is the level, "written" is not) |
| F17 | First eval (2026-11-29, `extract_v2`, 10 cases x 3 runs) | Latency tail: 2 of 30 extractions took over 25 s (25.1 s, 34.4 s), and 1 of 62 API calls hit the 25 s client timeout and was retried. API Gateway stops waiting at about 30 s. | Baseline (2026-11-30, 40 cases x 3): 3 of 240 calls timed out at 25 s and were retried; slowest extractions 38.6 s, 32.9 s and 32.0 s. v3 (2026-11-30): slower, mean 14.6 s per extraction (v2 8.6 s), 90th percentile 20.0 s, slowest 31.8 s; 4 of 120 over 25 s. Decided (2026-11-30, ADR-022): no API Gateway; Lambda behind a Function URL with a 120 s timeout, so extraction stays synchronous. |
| F18 | Baseline (2026-11-30, 40 cases x 3) | Language levels are not put into English or reduced to the level: "courant", "vloeiend", "Sehr gute Deutschkenntnisse" kept as written (non-English cases: languages F1 0.46), "B2 or above" and "very good written" kept whole, and stated levels dropped ("Good English" became no level, 6 cases). `extract_v2` already says "values in English". | 2.8 `extract_v3` candidate: the level rule from the labelling guide, with examples. v3 (2026-11-30): mostly fixed, `languages` F1 0.95 (non-English cases 0.46 → 0.96); left: a stated "good" or "clear" still dropped (005, 012, 024, 035). `extract_v4` (2026-12-15): "good" and "clear" mostly kept; left: French level words not translated (013, 2/3) |
| F19 | Baseline (2026-11-30, 40 cases x 3) | Rules the guide has and `extract_v2` does not, each 2/3 or 3/3: "Staff" became senior (024), the agency's name was taken as company (034), "No degree required" became an education text (026), a year was guessed for "by Friday, 12 March" (027), seniority inferred from "3 à 5 ans" (013), "up to three years" became 0-3 (039), and the platform was dropped when its services were listed ("Azure: Functions, AKS", 012 3/3; AWS in 004 2/3) | 2.8 `extract_v3` candidate: state those rules in the prompt. v3 (2026-11-30): fixed except a guessed year once (024, 1/3) and the platform dropped once (012, 1/3) |
| F20 | Baseline (2026-11-30, 40 cases x 3) | Two labels the model disagrees with every run, worth a second look: 038 location "Luxembourg" (the model says "Luxembourg City, Luxembourg", which the posting also says) and 035 "Embedded Linux" (labelled Linux). | Decided (2026-11-30): 038 is now "Luxembourg City, Luxembourg" (the most specific place the posting gives, a rule added to the guide); 035 stays Linux ("embedded" is a qualifier, rule 5) |
| F21 | v3 (2026-11-30) | New with v3: human languages listed as nice-to-have skills when the posting offers them as alternatives ("German, French or Italian is a plus", 025, 033, 038; 1/3 to 2/3 runs). v3's alternatives rule is applied to languages. | `extract_v4` candidate: the alternatives rule is for technical skills only. A code guard (drop known language names from the skill lists) is the fallback. Done in `extract_v4` (2026-12-15): 10 → 0 in the first draft's gold run; no code guard needed |
| F22 | 2026-11-30, `make judge` (2 runs, 20 pairs each) | The judge gives usefulness 5 to every explanation (40 of 40), even one where it names `internal_terms` (its rubric says 2 for several internal terms). A grade that never varies cannot tell explanations apart. Faithfulness does vary (four 3s for "strong fit" at 72-85). | 2.7 measures it against a person; `judge_v2` (stricter usefulness anchors, or grading against a list of required checks) if the person's grades differ. Better with judge_v2 and the checks in code (2026-11-30): 3 of 20 below 5, mean 4.65 against the second model's 3.70; still lenient, and never flags `no_priorities` |
| F23 | 2026-11-30, 2.7 | The first `human_grades.json` was filled in by Claude, not by a person (every note said so). Calibration against a model would make the judge look checked when it was not. | Done: the grades file names its grader, and the report shows it; Claude's grades kept as a labelled second opinion; the person grades in a fresh file |
| F24 | 2026-12-14, recording the demo (3.9) | Every model call failed with 404: OpenAI shut `gpt-5-mini` down on 2026-12-11. Its successors refuse function tools with reasoning on Chat Completions ("use /v1/responses or set reasoning_effort to 'none'"). | Done (ADR-029): `gpt-5.4-mini` through the Responses API, stateless, encrypted reasoning sent back. Eval (40 x 3): same skills found (`all_skills` F1 0.95), but nice-to-have F1 0.84 → 0.78 ("X or Y" back to required, F3) and title 1.00 → 0.95 (qualifiers dropped); 4.0 s per extraction instead of 9-15 s, $0.0037 instead of $0.0020. An `extract_v4` for the new model is the next prompt step; the judge's `gpt-5.1` shuts down 2027-04-01 |
| F25 | 2026-12-16, `make judge` on `gpt-5.4-mini` | The verdict check in code called 8 of 20 verdicts too positive; 4 of them were not. It took any "strong" in the first sentence for the verdict, also in "a moderate fit: your experience is strong". `gpt-5-mini` never wrote that, so it did not show before. Both judges named exactly the 4 real ones. | Done (2026-12-16): only the word that describes the fit or match itself counts, the first one in the sentence. The November results do not change |
| F26 | 2026-12-16, CI of #61 | Docker Hub refused image pulls from GitHub's runners (401, then 429) for a while. The integration tests failed before they started: testcontainers pulls its helper image (ryuk) and Postgres once each, with no retry. | Done (2026-12-16): the `backend` job pulls the Postgres image first, up to 5 tries over 2.5 minutes, and runs without ryuk. The jobs with a service container keep GitHub's own 3 tries, about 10 seconds in all |

## Stretch (only after v1 is deployed)

- [ ] **S.1** Neo4j skills graph (skill → related skill → role) used by the matcher
- [ ] **S.2** Streaming responses (server-sent events)
- [ ] **S.3** Infrastructure as code (Terraform or AWS CDK)
- [ ] **S.4** Async background jobs with SQS for large uploads
