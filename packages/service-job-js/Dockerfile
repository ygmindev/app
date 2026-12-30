# syntax=docker/dockerfile:1

FROM node:24-slim AS builder

ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"
ENV CI=true

RUN corepack enable

WORKDIR /app

# dependencies first: this layer only changes with the lockfile, not with source edits
COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY patches ./patches
COPY --parents packages/*/package.json ./

# the libraries are not linked in the lockfile: they are installed through their own packages
RUN --mount=type=cache,id=pnpm,target=/pnpm/store \
  pnpm install --frozen-lockfile --ignore-scripts --store-dir /pnpm/store \
  --filter . \
  --filter @service/job \
  --filter @tool/task \
  --filter @lib/backend \
  --filter @lib/config \
  --filter @lib/frontend \
  --filter @lib/model \
  --filter @lib/shared

COPY tsconfig*.json ./
COPY packages/lib-backend-js ./packages/lib-backend-js
COPY packages/lib-config-js ./packages/lib-config-js
COPY packages/lib-frontend-js ./packages/lib-frontend-js
COPY packages/lib-model-js ./packages/lib-model-js
COPY packages/lib-shared-js ./packages/lib-shared-js
COPY packages/service-job-js ./packages/service-job-js
COPY packages/tool-task-js ./packages/tool-task-js

RUN pnpm run run workerBuild --app=@service/job --environment=production --no-interactive

FROM node:24-slim AS runner

ARG WORKER_VERSION=v1

ENV NODE_ENV=production
ENV NODE_RUNTIME=CONTAINER
ENV RESTATE_CONNECT_NAME="jobs-${WORKER_VERSION}"

WORKDIR /app

COPY --from=builder /app/__build__ ./

USER node

CMD ["node", "worker.js"]
