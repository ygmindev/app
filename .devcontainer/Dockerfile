ARG NODE_VERSION=24
FROM node:${NODE_VERSION}-bookworm-slim

ARG PNPM_VERSION=12.3.4
ARG PYTHON_VERSION=3.13.12

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    git \
    jq \
    ripgrep \
    && rm -rf /var/lib/apt/lists/*

# Enable pnpm pinned to PNPM_VERSION
RUN corepack enable && corepack prepare "pnpm@${PNPM_VERSION}" --activate

# Install uv and pinned Python
COPY --from=ghcr.io/astral-sh/uv:0.13.0 /uv /uvx /usr/local/bin/
ENV UV_PYTHON_INSTALL_DIR=/opt/uv/python
RUN uv python install "${PYTHON_VERSION}"

WORKDIR /workspace
