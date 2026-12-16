---
name: scaffold-feature
description: Scaffold compliant React components, pages, hooks, entity resources, tasks, workflows, or Python modules using @tool/task templates.
---
# Scaffold Feature (`pnpm run run generate`)

Use `packages/tool-task-js/templates/` via `pnpm run run generate` instead of hand-creating boilerplate files.

## Steps

1. Inspect available templates in `packages/tool-task-js/templates/` (e.g. `react-component-js`, `react-page-js`, `react-hook-js`, `entity-resource-js`, `config-js`, `task-js`, `workflow-js`, `class-py`, `function-py`).
2. Check which `{{VARIABLE}}` placeholders the chosen template uses (commonly `NAME`, `MODULE`, `ROOT`, `DIRECTORY`).
3. Run `generate` non-interactively with explicit variables:
   ```bash
   pnpm run run generate --template=react-component-js --module=core --name=MyWidget --no-interactive
   ```
4. Review the generated files (tests are automatically moved from `/src/` to `/tests/`) and fill in business logic following the scoped rules.
5. Run `pnpm run run checkChanged --isFix=true --no-interactive` to verify lint and types.
