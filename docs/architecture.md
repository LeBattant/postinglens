# Architecture

How PostingLens is put together: what runs where on AWS, how the code is layered, and what
happens during the two requests that matter, extracting a posting and matching it against a
profile. The reasons behind each choice are in [decisions.md](decisions.md) (ADR-nnn below).

## On AWS

```mermaid
flowchart LR
    user([Browser])

    subgraph web [Frontend]
        cf[CloudFront<br/>CSP, HSTS, app routes]
        site[(S3 bucket<br/>private, OAC)]
    end

    subgraph api [API]
        url[Function URL<br/>alias live]
        fn[Lambda<br/>container image<br/>FastAPI + Mangum]
    end

    db[(RDS Postgres 17<br/>pgvector, TLS)]
    uploads[(S3 bucket<br/>uploads)]
    secrets[Secrets Manager]
    openai[OpenAI API]
    cw[CloudWatch<br/>logs, metrics,<br/>dashboard, 5xx alarm]
    sns[SNS email]

    subgraph ci [GitHub Actions]
        gha[CI, then Deploy<br/>OIDC role]
    end
    ecr[(ECR)]

    user -->|static files| cf --> site
    user -->|API calls, CORS| url --> fn
    fn --> db
    fn --> uploads
    fn -->|cold start| secrets
    fn --> openai
    fn -->|logs| cw --> sns
    gha --> ecr
    gha -->|new version, migrate, move alias| fn
    gha -->|build, sync, invalidate| site
```

- **Frontend** ([ADR-026](decisions.md), [ADR-027](decisions.md)): React 19, built by Vite into
  static files in a private S3 bucket that only CloudFront can read. A CloudFront Function
  serves `index.html` for app routes such as `/postings/123`; a strict Content-Security-Policy
  allows scripts from the site only and network calls to the API only.
- **API** ([ADR-022](decisions.md)): the FastAPI app in a Lambda container image, behind a
  Function URL with no API Gateway. An extraction can take over 30 s (API Gateway's limit);
  the function's timeout is 120 s. The URL belongs to the alias `live`, which deploys move.
- **Database** ([ADR-023](decisions.md)): RDS Postgres with pgvector, reachable from the
  internet but only over verified TLS, with a random password for a role that is not a
  superuser. Lambda stays outside a VPC: a NAT gateway would cost more than everything else.
  Postgres also holds the rate limit buckets, so every Lambda container shares them.
- **Secrets**: the database URL and the OpenAI key are read from Secrets Manager at cold
  start, not stored in the function's environment.
- **Monitoring** ([ADR-025](decisions.md)): requests, errors and latency come from the
  Function URL's own metrics; LLM latency, tokens and failures from metric filters on the
  `llm call` log line. One dashboard; one alarm on 5xx that emails through SNS.
- **Deploys** ([ADR-024](decisions.md)): after CI passes on `main`, GitHub Actions assumes an
  AWS role through OIDC (no stored AWS keys), pushes the image to ECR, publishes a Lambda
  version, runs the migrations with that version, then moves `live` to it. If `/health` or
  `/ready` fail, the alias moves back. The frontend job builds with the live API's URL and
  syncs to the bucket.

Locally, Docker Compose runs the same Postgres + pgvector image, the API (on the host with hot
reload, or from the image), and Vite's dev server; uploads go to a folder instead of S3.

## Code layout

| Folder | What it holds |
|---|---|
| `app/api` | HTTP routes: request and response models, auth and rate limit dependencies, nothing else |
| `app/services` | The use cases: postings, extraction, profiles, matching, skills, embeddings, uploads |
| `app/llm` | Provider-neutral LLM layer: client interface (OpenAI behind it), tool loop, tools, structured output with repair, prompt loading, call recording |
| `app/db` | SQLAlchemy models, sessions, Alembic migrations, the Lambda "migrate" mode |
| `app/core` | Settings, logging, request IDs, errors as problem+json, API keys, rate limiting |
| `prompts/` | Versioned prompt files (`extract_v4.md`, `explain_v1.md`, ...) |
| `eval/` | Gold set, scoring, judge, calibration, reports |
| `frontend/` | React app; its API types are generated from the backend's OpenAPI schema |
| `infra/` | AWS setup steps and teardown (`infra/README.md`), IAM policies, dashboard, CloudFront files |

Routes call services; services call `app/llm` through an `LLMClient` interface, so tests and
the eval's replay mode swap in a fake client without touching the services.

## Extracting a posting

`POST /postings/{id}/extractions`: the posting's text (pasted, or taken from an uploaded PDF)
becomes structured requirements.

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant A as API
    participant P as Postgres
    participant M as OpenAI

    B->>A: POST /postings/{id}/extractions (X-API-Key)
    A->>P: key hash → user, then take 10 tokens from the key's bucket (row lock)
    A->>P: load the posting, scoped to this user
    A->>M: prompt extract_v4 + posting in a tagged block with a random id
    loop until the model answers (bounded)
        M-->>A: tool call: lookup_skill_aliases / search_similar_postings
        A->>P: skill aliases / vector search over this user's earlier postings
        A->>M: tool results
    end
    M-->>A: JSON matching the strict schema
    A->>A: validate (Pydantic), one repair call with the exact errors if invalid
    A->>A: normalize skill names, remove duplicates
    A->>P: store the extraction (a failed one too, with its reason)
    A->>M: embed the posting's chunks (best effort, for later searches)
    A-->>B: 201 with the requirements
```

1. **Request ID and logging.** Middleware gives each request an ID, returned in
   `X-Request-ID`, and logs one line for it.
2. **Auth and rate limit.** The API key is looked up by its SHA-256 hash
   ([ADR-006](decisions.md)). Every request costs 1 token; a request that calls the model costs
   10, charged before any work starts, so a refused request never reaches the model
   ([ADR-015](decisions.md)). Refill and take are one SQL statement under a row lock.
3. **Untrusted text is data.** The posting goes into a tagged block whose tag name includes a
   random id per request, followed by a reminder of the task. A posting cannot close the block
   early with a fake end tag ([ADR-018](decisions.md), finding F7).
4. **Tool loop.** The model may look up canonical skill names and search the user's own earlier
   postings (pgvector). Every tool gets the user from the request, never from the model's
   arguments, so it can only read that user's data. A tool error comes back to the model as a
   result it can react to.
5. **Structured output.** The JSON schema the model must follow is generated from the Pydantic
   model that validates the answer, so the two cannot disagree. An invalid answer gets one
   repair attempt with field-level errors; after that the API answers 502.
6. **Every model call is recorded** in `llm_calls` (tokens, latency, estimated cost), in its own
   transaction, so the cost of a failed request is not rolled back with it.

## Matching a posting against a profile

`POST /postings/{id}/matches` with a profile (structured from a CV by the same structured
output path as above), against the posting's latest extraction.

1. **Scores in code** ([ADR-014](decisions.md)): `app/services/matching.py` is pure functions:
   required and nice-to-have skills (with implied skills, such as "AWS" from "Amazon S3"),
   years of experience (overlapping jobs counted once), languages, work mode, location and
   seniority, each weighted into an overall score. The same inputs always give the same
   scores.
2. **Explanation by the model:** it reads the scores and may fetch parts of the profile through
   `get_profile_section`. It explains the scores and never changes them. If it fails, the match
   is stored without an explanation.

## Evaluation

The `eval/` harness runs the real extraction (prompt, tool loop, validation, normalization) on
40 human-reviewed postings, 3 runs each, and scores each field; a separate run has an LLM judge
grade match explanations, with rule checks in code. Results are in the README. In CI,
`eval-smoke` replays recorded model answers through the whole harness, so a change that moves
any score fails without an API key or cost.
