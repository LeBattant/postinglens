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
