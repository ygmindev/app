---
name: verify-changes
description: Run fast git-diff-aware linting, formatting, TypeScript typeChecking, and targeted tests across modified JS/TS and Python packages.
---
# Verify Changes (`pnpm run run checkChanged`)

Run deterministic local checks before finishing edits or opening a PR.

## Steps

1. Run the affected-file check workflow:
   ```bash
   pnpm run run checkChanged --no-interactive
   ```
   - Pass `--isFix=true` to auto-fix ESLint and Ruff issues.
   - Pass `--withTests=true` to also run Jest tests related to the changed JS/TS files and the `pytest` suites of affected Python packages.
   - Pass `--base=main` to include branch commits as well as working-tree changes.
2. For targeted TypeScript checking or JS/TS unit tests:
   ```bash
   pnpm run run typeCheck --no-interactive   # whole project; fails only on errors not in .typecheck-baseline.json
   pnpm run run test --app=@lib/config --match=<SymbolName> --no-interactive
   ```
3. For targeted Python unit tests:
   ```bash
   pnpm run run testPython --app=<package-py> --include=<test_path> --no-interactive
   ```
4. Fix any failures and re-run until all checks exit `0`.
