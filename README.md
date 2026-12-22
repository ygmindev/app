# yg/app

Polyglot monorepo containing TypeScript/React/Node apps, services, and shared libraries (`pnpm` workspaces) alongside Python libraries and services (`uv` workspace).

## Quickstart (Devcontainer)

1. Open this repository in VS Code or Cursor with the Dev Containers extension installed.
2. Run **Dev Containers: Reopen in Container** — it builds `.devcontainer/Dockerfile` via `docker-compose.yml` (Node 24, pnpm 12.3.4, Python 3.13.12, `uv`) and runs `pnpm install --frozen-lockfile && uv sync --frozen` automatically.

> **Note:** If you use the devcontainer, run `pnpm install` only inside the container (not on a macOS host) to avoid platform conflicts in per-package `node_modules`.

### Local setup (without Devcontainer)

Ensure Node `>24`, `pnpm@12.3.4`, and `uv` (Python `3.13`) are installed, then run:

```sh
pnpm install && uv sync
```

`pnpm install` automatically installs the `lefthook` pre-commit hook (formats and lints staged files).

## Daily commands

All tasks are orchestrated through `@tool/task`:

```sh
pnpm run run --list
pnpm run run checkChanged --no-interactive
```

## Engineering & Agent Guide

See [`AGENTS.md`](./AGENTS.md) for the package map, task runner reference, coding conventions, and PR guidelines.

