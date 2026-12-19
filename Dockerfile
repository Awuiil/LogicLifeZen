# Build: docker build -t weather-agent:dev .
# The image contains only code and dependencies; .env and the private key are injected via K8s Secrets.
# If Docker Hub is unreachable, switch the base image source, e.g.:
#   docker build --build-arg PYTHON_IMAGE=docker.m.daocloud.io/library/python:3.12-slim-bookworm -t weather-agent:dev .
ARG UV_IMAGE=ghcr.io/astral-sh/uv:python3.12-bookworm-slim
ARG PYTHON_IMAGE=python:3.12-slim-bookworm

# ---------- Build stage: install dependencies from uv.lock with uv ----------
FROM ${UV_IMAGE} AS builder
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON_PREFERENCE=only-system
WORKDIR /app

# Install dependencies first so this layer stays cached across code changes
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

COPY README.md ./
COPY app ./app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# ---------- Runtime stage ----------
FROM ${PYTHON_IMAGE}
RUN useradd --create-home --uid 10001 app
COPY --from=builder --chown=app:app /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1
WORKDIR /app
USER 10001
EXPOSE 8000
CMD ["uvicorn", "app.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
