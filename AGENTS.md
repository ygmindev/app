# AGENTS.md — Monorepo Engineering Guide

This is a polyglot monorepo of TypeScript/React/Node packages (`pnpm` workspaces, versions pinned in `package.json` `packageManager` / `engines`) and Python packages (`uv` workspace, versions pinned in the root `pyproject.toml` / `.python-version`). List packages with `ls packages/`; do not rely on counts in docs.

## 1. Package Map

- **Frontend apps (`@app/*`)**: `app-web-main-js`, `app-web-ai-js`, `app-web-internal-js`, `app-web-kfn-js`, `app-web-template-js`, `app-native-js`
- **Node services (`@service/*`)**: `service-main-js`, `service-ai-js`, `service-internal-js`, `service-job-js`, `service-lambda-js`
- **Shared JS/TS libraries (`@lib/*`)**: `lib-shared-js`, `lib-frontend-js`, `lib-backend-js`, `lib-model-js`, `lib-config-js`
- **Python libraries (`lib_*`)**: `lib-shared-py`, `lib-model-py`, `lib-config-py`, `lib-ai-py`, `lib-quant-py`
- **Python services (`service_*`)**: `service-main-py`, `service-ai-py`, `service-job-py`
- **Tooling & assets**: `tool-task-js` (`@tool/task`), `asset-static` (`@asset/static`)

## 2. Task Orchestration (`@tool/task`)

Always use `pnpm run run <task>` (never `npm`, `yarn`, `poetry`, or raw `pip`):

- **Task vs. workflow**: a task is one function (`*.task.ts`): CLI tasks live in `tool-task-js` and call each other directly. A workflow (`*.workflow.ts`) is a durable Restate job made of steps: it lives in `lib-backend-js`, is registered in `@lib/config/orchestrator/orchestrator.ts`, and never runs from the CLI.
- **Python steps**: workflows, schedules and job status live in JS. A workflow that needs Python has a step that runs one served by `service-job-py` (e.g. `marketDataCollect`): keep its name and input compatible, as both workers are deployed separately.
- **Worker deploys**: `.github/workflows/deploy-workers.yaml` deploys the workers in `@lib/config/orchestrator/orchestrator.ts` (`workers`) on each push to `main`, each version as its own Cloud Run service that the orchestrator calls over HTTP. The host is behind `ContainerHost`: to change vendor, replace `_ContainerHost.ts`.
- Discover all tasks, aliases, and flags:
  - `pnpm run run --list` (or `--list --json`)
  - `pnpm run run <task> --help`
- Always pass `--no-interactive` (auto-enabled when stdin is not a TTY or `CI=true`) and explicit `--key=value` flags in automated/agent shells.
- Aliases are auto-derived from camelCase initials (e.g. `typeCheck` → `tc`, `checkChanged` → `cc`), and can be pinned via `buildTask({ alias })` when needed to avoid collisions (duplicate explicit aliases fail at startup).
- Key daily tasks:
  - `pnpm run run checkChanged --no-interactive` (`cc`) — lint modified JS/TS and Python files, type-check the whole TS project (`tsc`) and Python workspace (`ty`), and with `--withTests=true` run Jest tests related to the changed JS files in every package (Jest follows the real import graph, so dependents are covered) plus pytest for all Python packages. If a dependency or config file changes (`package.json`, lockfiles, `tsconfig*`, `eslint.config.*`, `pyproject.toml`, …) everything runs (`--isFix=true`, `--base=<ref>`)
  - `pnpm run run lint --files=path/to/file.ts --no-interactive` (`l`) — ESLint + standalone Prettier (`eslint-config-prettier`, loads `@lib/config/node/lint/eslint.config.ts` directly via `jiti`)
  - `pnpm run run lintPython --files=path/to/file.py --no-interactive` (`lp`) — `uv run ruff check --fix` + `uv run ruff format`
  - `pnpm run run typeCheck --no-interactive` (`tc`) — `tsc --noEmit` on the whole project (or scoped with `--app` / `--project`)
  - `pnpm run run typeCheckPython --files=path/to/file.py --no-interactive` (`tcp`) — `uv run ty check` on Python packages or files
  - `pnpm run run test --app=<pkg-js> --match=<pattern> --no-interactive` (`t`) — Jest tests (`--files=<abs paths>` runs only related tests)
  - `pnpm run run testPython --app=<pkg-py> --include=<path> --no-interactive` (`tp`) — `uv run pytest`
  - `pnpm run run generate --template=<name> --<VAR>=<value> --no-interactive` (`g`) — scaffold compliant modules from `packages/tool-task-js/templates/`

## 3. Core Coding Conventions

### TypeScript / JavaScript
- **Folder-per-symbol**: Co-locate `<Name>/<Name>.ts(x)`, `<Name>.models.ts`, `<Name>.constants.ts`, `<Name>.library.tsx`; mirror tests under `tests/unit/.../<Name>.spec.ts` using `withTest`.
- **Vendor / platform adapters**: Wrap third-party libraries or platform-specific code in internal `_<Name>.ts(x)` + `_<Name>.models.ts`, exposing a clean `<Name>.ts(x)` facade.
- **Types & imports**: Use `type` (never `interface`), inline type imports (`import { type Foo } from '...'`), and non-relative workspace aliases (`@lib/shared/...`, `@lib/frontend/...`, `@tool/task/...`).
- **Sorting & formatting**: ESLint + Prettier (`.prettierrc.json` & `@lib/config/node/lint/_lint.ts`) enforce `perfectionist` alphabetical sorting for imports, enums, object keys, JSX props, and class members, plus single quotes, trailing commas, and `100`-char print width.
- **Environment variables**: declare them in `@lib/config/environment/environment.models.ts`, prefixed with `SERVER_` on the server (never `SERVER_APP_` for secrets: that prefix is inlined into frontend bundles). Exception: names that a vendor SDK reads itself (e.g. `RESTATE_CONNECT_KEY`). Read them via literal `process.env.NAME` so bundled code can inline them.
- **Safety**: Handle promises explicitly (`@typescript-eslint/no-floating-promises`) and never mutate function parameters (`no-param-reassign`).

### Python (`packages/*-py`)
- **Tooling**: `uv` + `ruff` (`line-length = 100`) + `ty` everywhere (configured centrally in root `pyproject.toml`). Never use `poetry`, `black`, `flake8`, `mypy`, or `pip`.
- **Style**: Python `3.13` PEP 695 generic syntax (`class Foo[TParams: BaseModel]:`), `lib_shared.core.utils.base_model.base_model.BaseModel`, and mirrored tests under `tests/.../<name>_test.py`.
- **Layout**: one public symbol per `<name>/<name>.py` with a re-exporting `__init__.py`; types, protocols and models live in that same file (no `<name>_models.py`), constants in `constants.py`. Closely related symbols may share a folder (e.g. `market_service/<kind>_market_service.py`) with the `__init__.py` re-exporting them. Python folders and files are always `snake_case`.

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
- **Hooks**: `.claude/settings.json` → `.claude/hooks/*.mjs` (dependency-free Node; Cursor loads Claude hooks by default). `format-after-edit.mjs` runs fast formatting (`prettier` / `ruff`); full lint + type-check runs via `pnpm run run checkChanged --no-interactive` and PR CI (`.github/workflows/ci.yaml`).
- **Personal overrides**: Keep shared team rules in `.claude/settings.json` and `AGENTS.md`. Personal overrides belong in `.claude/settings.local.json` and `CLAUDE.local.md` (both gitignored).
- **Secrets**: `.env`, `.env.local` and `.secrets/` are never read by agents (see `permissions.deny`); tracked config lives in `.env.public`. Never hardcode tokens in source.

## 6. Pull Requests & Agent-Authored PRs

- **PR titles**: Follow Conventional Commits (e.g. `feat(scope): ...`, `fix: ...`) — enforced by `.github/workflows/pr-title.yaml` because `main` uses squash merging.
- **Agent-authored PRs**:
  - The human who started the agent owns the PR.
  - A different human must review and approve it; bot or agent approvals never count toward required reviews.
  - Apply the `coding-agent` label so agent-authored PRs can be tracked for merge and revert rates.
- **Pre-commit hook**: `pnpm install` installs `lefthook` (`lefthook.yml`) automatically to format and lint staged files only. Type-checking and tests run via `checkChanged` and CI.
