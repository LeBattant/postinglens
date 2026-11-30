# syntax=docker/dockerfile:1
#
# Two images from one file (ADR-022):
#   docker build --target lambda -t postinglens:lambda .   AWS Lambda, behind a Function URL
#   docker build --target local  -t postinglens:local  .   uvicorn, non-root (docker compose)
#
# Dependencies come from uv.lock only (--locked), without the dev group, and are installed in a
# builder stage, so uv itself and its cache never reach either image.

ARG PYTHON_VERSION=3.12
ARG UV_VERSION=0.13.7

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv


# ---------------------------------------------------------------------------------------------
# Lambda image
# ---------------------------------------------------------------------------------------------

# Built on the Lambda base image itself, so uv picks wheels for its Python and glibc.
FROM public.ecr.aws/lambda/python:${PYTHON_VERSION} AS lambda-builder
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
# The exported requirements carry the lockfile's hashes, and uv checks them on install.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv export --locked --no-dev --no-emit-project --format requirements.txt \
        --output-file /tmp/requirements.txt \
    && uv pip install --requirements /tmp/requirements.txt --target /opt/deps

FROM public.ecr.aws/lambda/python:${PYTHON_VERSION} AS lambda
COPY --from=lambda-builder /opt/deps ${LAMBDA_TASK_ROOT}
COPY alembic.ini ${LAMBDA_TASK_ROOT}/
# The RDS CA bundle, for sslmode=verify-full in the AWS DATABASE_URL (ADR-023):
# sslrootcert=/var/task/certs/rds-global-bundle.pem
COPY certs/rds-global-bundle.pem ${LAMBDA_TASK_ROOT}/certs/
COPY prompts/ ${LAMBDA_TASK_ROOT}/prompts/
COPY app/ ${LAMBDA_TASK_ROOT}/app/
# The Lambda filesystem is read-only apart from /tmp, and bytecode cannot be written next to
# the code at run time, so compile it now: a faster cold start.
RUN python -m compileall -q ${LAMBDA_TASK_ROOT}/app
CMD ["app.lambda_handler.handler"]


# ---------------------------------------------------------------------------------------------
# Local image
# ---------------------------------------------------------------------------------------------

FROM python:${PYTHON_VERSION}-slim AS local-builder
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# Same base as the builder, so the virtualenv's paths and its Python stay valid.
FROM python:${PYTHON_VERSION}-slim AS local
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
COPY --from=local-builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY alembic.ini ./
COPY prompts/ prompts/
COPY app/ app/
# Uploads go to var/uploads (STORAGE_LOCAL_DIR); the only folder the app user may write to.
RUN mkdir -p var/uploads && chown app:app var/uploads
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
