import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { AGENT_PATCH_FILENAME, AGENT_SOLUTION_FILENAME } from '@tool/task/agent/agent.constants';
import { type IssueModel, type IssueSolutionModel } from '@tool/task/agent/agent.models';
import {
  SOLVE_ISSUE,
  SOLVE_ISSUE_ERROR_MAX_LENGTH,
  SOLVE_ISSUE_RETRIES,
} from '@tool/task/agent/tasks/solveIssue/solveIssue.constants';
import {
  type SolveIssueModel,
  type SolveIssueParamsModel,
} from '@tool/task/agent/tasks/solveIssue/solveIssue.models';
import { CodingAgent } from '@tool/task/agent/utils/CodingAgent/CodingAgent';
import { issuePrompt } from '@tool/task/agent/utils/issuePrompt/issuePrompt';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { stripVTControlCharacters } from 'node:util';

const CHECK_ARGS = [
  'run',
  'run',
  'checkChanged',
  '--isFix=true',
  '--withTests=true',
  '--no-interactive',
];

export const solveIssue = buildTask<SolveIssueParamsModel, SolveIssueModel>({
  description:
    'Let the coding agent resolve an issue, verify with checkChanged, and write a patch to --outDir. ' +
    'Edits the working tree and runs agent-written code: never give this step a GitHub token.',

  name: SOLVE_ISSUE,

  prompts: [{ key: 'issuePathname' }, { key: 'outDir' }, { isOptional: true, key: 'model' }],

  task: async ({ issuePathname, model, outDir }) => {
    if (!issuePathname || !outDir) {
      throw new InvalidArgumentError('issuePathname and outDir are required');
    }
    const root = fromRoot();
    const issue = JSON.parse(readFileSync(resolve(root, issuePathname), 'utf8')) as IssueModel;

    const git = async (...args: Array<string>): Promise<string> => {
      const { isSuccess, output, stdout } = await runCommand({
        args,
        command: 'git',
        isSilent: true,
        root,
      });
      if (!isSuccess) throw new Error(`git ${args[0]} failed: ${output}`);
      return stdout;
    };
    if (await git('status', '--porcelain')) {
      throw new InvalidArgumentError('the working tree must be clean; use a separate worktree');
    }
    const base = (await git('rev-parse', 'HEAD')).trim();

    const agent = new CodingAgent();
    let modelF = model ?? '';
    const attempt = async (error?: string): Promise<string | undefined> => {
      const result = await agent.run({
        model: modelF || undefined,
        prompt: issuePrompt({ error, issue }),
        root,
      });
      modelF = result.model;
      if (!result.isSuccess) return `The coding agent failed:\n${result.output}`;
      if (!(await git('status', '--porcelain'))) return 'No files were changed.';
      const check = await runCommand({ args: CHECK_ARGS, command: 'pnpm', root });
      return check.isSuccess ? undefined : check.output;
    };

    let error: string | undefined;
    for (let i = 0; i <= SOLVE_ISSUE_RETRIES; i += 1) {
      logger.info(`solveIssue: #${issue.number}, attempt ${i + 1}/${SOLVE_ISSUE_RETRIES + 1}`);
      error = await attempt(error);
      if (error === undefined) break;
      error = stripVTControlCharacters(error).slice(-SOLVE_ISSUE_ERROR_MAX_LENGTH);
    }

    await git('add', '--all');
    const changed = await git('diff', '--cached', '--name-only', base);
    if (!changed) throw new Error(`the agent produced no changes. ${error ?? ''}`);

    const outDirF = resolve(root, outDir);
    mkdirSync(outDirF, { recursive: true });
    // let git write the file: patches are whitespace-sensitive and may be binary
    const patchPathname = resolve(outDirF, AGENT_PATCH_FILENAME);
    await git('diff', '--cached', '--binary', `--output=${patchPathname}`, base);
    const solution: IssueSolutionModel = { error, isSuccess: error === undefined, model: modelF };
    writeFileSync(resolve(outDirF, AGENT_SOLUTION_FILENAME), JSON.stringify(solution, null, 2));
    return solution;
  },
});
