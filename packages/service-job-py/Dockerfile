# syntax=docker/dockerfile:1

# build from the root of the repository: docker build -f packages/service-job-py/Dockerfile .
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ARG WORKER_VERSION=v1

ENV NODE_ENV=production
ENV NODE_RUNTIME=CONTAINER
ENV PATH="/app/.venv/bin:$PATH"
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV PYTHONUNBUFFERED=1
ENV RESTATE_CONNECT_NAME="jobs-py-${WORKER_VERSION}"
ENV UV_LINK_MODE=copy

WORKDIR /app

# libatomic1: node bundled with playwright, libgomp1: lightgbm
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 libgomp1 \
  && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock .python-version ./
COPY --parents packages/*-py ./

RUN --mount=type=cache,id=uv,target=/root/.cache/uv \
  uv sync --frozen --no-dev --package service-job

RUN playwright install --with-deps --only-shell chromium

RUN useradd --create-home worker
USER worker

CMD ["python", "-m", "service_job.worker"]
