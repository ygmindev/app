# AGENTS.md — Monorepo Engineering Guide

This is a polyglot monorepo (`26` packages: `18` TypeScript/React/Node packages managed by `pnpm@12` on Node `>24`, and `8` Python `3.13.12` packages managed by `uv`).

## 1. Package Map

- **Frontend apps (`@app/*`)**: `app-web-main-js`, `app-web-ai-js`, `app-web-internal-js`, `app-web-kfn-js`, `app-web-template-js`, `app-native-js`
- **Node services (`@service/*`)**: `service-main-js`, `service-ai-js`, `service-internal-js`, `service-job-js`, `service-lambda-js`
- **Shared JS/TS libraries (`@lib/*`)**: `lib-shared-js`, `lib-frontend-js`, `lib-backend-js`, `lib-model-js`, `lib-config-js`
- **Python libraries (`lib_*`)**: `lib-shared-py`, `lib-model-py`, `lib-config-py`, `lib-ai-py`, `lib-quant-py`
- **Python services (`service_*`)**: `service-main-py`, `service-ai-py`, `service-job-py`
- **Tooling & assets**: `tool-task-js` (`@tool/task`), `asset-static` (`@asset/static`)

## 2. Task Orchestration (`@tool/task`)

Always use `pnpm run run <task|workflow>` (never `npm`, `yarn`, `poetry`, or raw `pip`):

- Discover all tasks, workflows, aliases, and flags:
  - `pnpm run run --list` (or `--list --json`)
  - `pnpm run run <task> --help`
- Always pass `--no-interactive` (auto-enabled when stdin is not a TTY or `CI=true`) and explicit `--key=value` flags in automated/agent shells.
- Key daily tasks:
  - `pnpm run run checkChanged --no-interactive` (`cc`) — lint & typeCheck modified JS/TS and Python files (`--isFix=true`, `--withTests=true`)
  - `pnpm run run lint --files=path/to/file.ts --no-interactive` (`l`) — ESLint fix/check (loads `@lib/config/node/lint/eslint.config.ts` directly via `jiti`)
  - `pnpm run run lintPython --files=path/to/file.py --no-interactive` (`lp`) — `uv run ruff check --fix` + `uv run ruff format`
  - `pnpm run run typeCheck --app=<pkg-js> --no-interactive` (`tc`) — `tsc --noEmit`
  - `pnpm run run test --match=<pattern> --no-interactive` (`t`) — Jest tests
  - `pnpm run run testPython --app=<pkg-py> --include=<path> --no-interactive` (`tp`) — `uv run pytest`
  - `pnpm run run generate --template=<name> --<VAR>=<value> --no-interactive` (`g`) — scaffold compliant modules from `packages/tool-task-js/templates/`

## 3. Core Coding Conventions

### TypeScript / JavaScript
- **Folder-per-symbol**: Co-locate `<Name>/<Name>.ts(x)`, `<Name>.models.ts`, `<Name>.constants.ts`, `<Name>.library.tsx`; mirror tests under `tests/unit/.../<Name>.spec.ts` using `withTest`.
- **Vendor / platform adapters**: Wrap third-party libraries or platform-specific code in internal `_<Name>.ts(x)` + `_<Name>.models.ts`, exposing a clean `<Name>.ts(x)` facade.
- **Types & imports**: Use `type` (never `interface`), inline type imports (`import { type Foo } from '...'`), and non-relative workspace aliases (`@lib/shared/...`, `@lib/frontend/...`, `@tool/task/...`).
- **Sorting & formatting**: ESLint + Prettier (`.prettierrc.json` & `@lib/config/node/lint/_lint.ts`) enforce `perfectionist` alphabetical sorting for imports, enums, object keys, JSX props, and class members, plus single quotes, trailing commas, and `100`-char print width.
- **Safety**: Handle promises explicitly (`@typescript-eslint/no-floating-promises`) and never mutate function parameters (`no-param-reassign`).

### Python (`packages/*-py`)
- **Tooling**: `uv` + `ruff` everywhere (configured centrally in root `pyproject.toml`). Never use `poetry`, `black`, `flake8`, or `pip`.
- **Style**: Python `3.13` PEP 695 generic syntax (`class Foo[TParams: BaseModel]:`), `lib_shared.core.utils.base_model.base_model.BaseModel`, and mirrored tests under `tests/.../<name>_test.py`.

### Scoped conventions (nested `AGENTS.md`)
- `lib-frontend-js` → also applies to every `app-*-js` package (React Native Web).
- `lib-backend-js` → also applies to every `service-*-js` package.
- `lib-model-js` → shared domain entities (keep in sync with `lib-model-py`).
- `lib-shared-py` → applies to all `packages/*-py`.

## 4. Config & Architecture Guardrails

- **Live configs (no bundling required)**: Root `eslint.config.mjs` loads `packages/lib-config-js/src/node/lint/eslint.config.ts` directly via `jiti`, and root `tsconfig.json` resolves workspace packages directly without `__dist__` config generation.
- Keep `@lib/model` (TypeScript) and `lib_model` (Python) schemas synchronized when modifying shared domain entities.
- See package-local `AGENTS.md` files in `lib-frontend-js`, `lib-backend-js`, `lib-model-js`, and `lib-shared-py` for domain-specific rules.

## 5. AI Tooling Layout (single source of truth)

All agents (Claude Code, Cursor, others) share one set of files — never duplicate them:
- **Instructions**: root + nested `AGENTS.md` (`CLAUDE.md` only imports `@AGENTS.md`). No `.cursor/rules`.
- **Skills**: `.claude/skills/<name>/SKILL.md` (read natively by both Claude Code and Cursor).
- **Hooks**: `.claude/settings.json` → `.claude/hooks/*.sh` (Cursor loads Claude hooks by default). Hooks must call the `@tool/task` CLI, not raw `eslint`/`ruff`.
