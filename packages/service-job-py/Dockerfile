# syntax=docker/dockerfile:1

# build from the root of the repository: docker build -f packages/service-job-py/Dockerfile .
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV NODE_ENV=production
ENV NODE_RUNTIME=CONTAINER
ENV PATH="/app/.venv/bin:$PATH"
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV PYTHONUNBUFFERED=1
ENV UV_LINK_MODE=copy

WORKDIR /app

# libatomic1: node bundled with playwright, libgomp1: lightgbm
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 libgomp1 \
  && rm -rf /var/lib/apt/lists/*

# cpu or gpu: gpu adds about 2 GB of libraries, and still runs on a machine without a GPU
ARG ACCELERATOR=cpu

# leaves out the model libraries of lib-ai that the worker does not import, and what only they need
ENV SYNC_OPTIONS="--frozen --no-dev --package service-job --group ${ACCELERATOR} \
  --no-install-package catboost \
  --no-install-package chronos-forecasting \
  --no-install-package hyperopt \
  --no-install-package lightgbm \
  --no-install-package nvidia-nccl-cu12 \
  --no-install-package prophet \
  --no-install-package statsforecast \
  --no-install-package torcheval \
  --no-install-package xgboost"

# dependencies are in their own layers: a change of the code does not download them again
COPY pyproject.toml uv.lock .python-version ./
COPY --parents packages/*-py/pyproject.toml ./

RUN --mount=type=cache,id=uv,target=/root/.cache/uv \
  uv sync $SYNC_OPTIONS --no-install-workspace

# openbb writes its modules on the first import, which the user of the worker cannot do
RUN python -c "import openbb"

RUN playwright install --with-deps --only-shell chromium

RUN useradd --create-home worker

COPY --parents packages/*-py ./

RUN --mount=type=cache,id=uv,target=/root/.cache/uv \
  uv sync $SYNC_OPTIONS

USER worker

CMD ["python", "-m", "service_job.worker"]
