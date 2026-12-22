# Dummy Agent Guardrail Harness

End-to-end guardrail test suite that opens scripted PRs using the same GitHub App identity as a real coding agent, waits for CI and GitHub rulesets, and asserts every guardrail behaved as expected — without invoking an LLM.

## Usage

```sh
# Preferred: task mints an installation token when GH_TOKEN is unset.
APP_ID="<app id>" \
INSTALLATION_ID="<installation id>" \
GITHUB_APP_PEM="$HOME/.secrets/<app>.private-key.pem" \
GITHUB_REPOSITORY="owner/repo" \
EXPECTED_CODE_OWNER="ygmindev" \
pnpm run run runAgentHarness --mode=smoke --no-interactive

# Or call the harness directly with a token you already have:
GH_TOKEN="<github-app-installation-token>" \
GITHUB_REPOSITORY="owner/repo" \
EXPECTED_CODE_OWNER="ygmindev" \
node .github/agents/dummy-agent/run.mjs
```

`runAgentHarness` modes: `smoke` (default, `baseline-full`, leaves the PR open), `suite` (every non-sandbox scenario), `sandbox` (`direct-push-main`), `all` (smoke, then suite, then sandbox). Flags and the env vars below are equivalent (`--githubRepository`, `--appId`, `--installationId`, `--githubAppPem`, `--keepPrs`, `--expectedCodeOwner`, `--baseBranch`, `--timeoutMinutes`).

### Environment Variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `GH_TOKEN` | Yes | — | GitHub App installation token (`contents: write`, `pull_requests: write`, no `workflows` permission). Used for both `git push` and `gh` API calls. |
| `GITHUB_REPOSITORY` | Yes | — | Target `owner/repo`. |
| `BASE_BRANCH` | No | `main` | Base branch for PRs. |
| `SCENARIOS` | No | `all` | Comma-separated scenario IDs from `scenarios.mjs`, or `all`. |
| `SANDBOX` | No | `false` | Set to `true` to include sandbox-only scenarios (`direct-push-main`). |
| `EXPECTED_CODE_OWNER` | No | `""` | Login or `org/team` slug expected in `reviewRequests` for `CODEOWNERS` scenarios. |
| `KEEP_PRS` | No | `false` | Set to `true` to leave PRs and branches open for manual inspection. |
| `TIMEOUT_MINUTES` | No | `45` | Max time to wait for PR checks to complete. |
| `GITHUB_RUN_ID` | No | timestamp | Suffix used to keep branch names unique. |
| `GITHUB_STEP_SUMMARY` | No | — | If set, appends the markdown report to this path. |

## Notes

- **Isolated worktree**: All commits are made in a temporary `git worktree` and cleaned up in `finally`, so your local working tree is never modified.
- **Identity matters for `CODEOWNERS`**: Always use a GitHub App installation token (not a personal token belonging to `EXPECTED_CODE_OWNER`), because GitHub silently refuses to self-request the PR author as a reviewer.
- **Labels**: Pre-create the `agent` label if the App does not have `issues: write` permission; missing labels are skipped with a warning.
