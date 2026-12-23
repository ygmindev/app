# yg/app

Polyglot monorepo containing TypeScript/React/Node apps, services, and shared libraries (`pnpm` workspaces) alongside Python libraries and services (`uv` workspace).

## Quickstart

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
