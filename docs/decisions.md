# Architecture Decision Records

Short records of the decisions that shaped this project. Each one says what was decided,
why, and what it costs. New decisions go at the bottom; superseded ones stay, marked as such.

Template:

```
## ADR-NNN: Title
- **Status:** Proposed | Accepted | Superseded by ADR-NNN
- **Date:** YYYY-MM-DD
- **Context:** the problem and the constraints
- **Decision:** what was chosen
- **Alternatives considered:** what else, and why not
- **Consequences:** what this makes easier, what it makes harder
```

---

## ADR-001: uv for Python project and dependency management
- **Status:** Accepted
- **Date:** 2026-11-26
- **Context:** The project needs reproducible installs locally, in CI and in the container
  image, with separate dev dependencies and a pinned Python version.
- **Decision:** Use `uv` with a standard `pyproject.toml` (PEP 621), a `[dependency-groups]`
  dev group, `.python-version` pinned to 3.12, and a committed `uv.lock`.
- **Alternatives considered:**
  - *Poetry:* mature, but slower and uses its own `[tool.poetry]` metadata format.
  - *pip + pip-tools:* works, but needs extra tooling for virtualenvs and Python versions.
- **Consequences:** Fast installs (noticeable in CI and Docker builds); `uv sync --locked`
  fails CI if the lockfile is out of date. Contributors need `uv` installed.

## ADR-002: Local development stack
- **Status:** Accepted
- **Date:** 2026-11-26
- **Context:** Development needs a Postgres with pgvector that behaves like the one on AWS,
  started with one command, and the API needs fast reloads while it changes daily.
- **Decision:**
  - `docker compose` runs `pgvector/pgvector:0.8.0-pg17`: an exact tag, not `latest`, and the
    same major Postgres version and pgvector version that RDS offers.
  - The API runs on the host (`make dev`, uvicorn `--reload`) until the Dockerfile exists;
    then it is added to compose so `docker compose up` starts everything.
  - No local S3 emulator for now. Uploads go behind a storage interface: a filesystem backend
    locally, S3 on AWS, and the S3 backend is unit-tested with a mocked S3 (`moto`).
- **Alternatives considered:**
  - *Postgres installed on the host:* the extension and version drift from RDS, and it is
    harder for anyone else to reproduce.
  - *MinIO in compose:* the usual S3 stand-in, but its community edition stopped shipping
    maintained prebuilt images in late 2025, so it would mean pinning an image that no
    longer gets fixes. *LocalStack:* heavier than needed for one bucket.
- **Consequences:** `docker compose up -d --wait` gives a ready database in seconds.
  The S3 code path only runs for real on AWS, so the deploy needs a smoke test that uploads
  a file.
