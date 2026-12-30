import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { UninitializedError } from '@lib/shared/core/errors/UninitializedError/UninitializedError';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import {
  AGENT_LABEL,
  AGENT_PATCH_FILENAME,
  AGENT_SOLUTION_FILENAME,
} from '@tool/task/agent/agent.constants';
import { type IssueModel, type IssueSolutionModel } from '@tool/task/agent/agent.models';
import { PUBLISH_SOLUTION } from '@tool/task/agent/tasks/publishSolution/publishSolution.constants';
import {
  type PublishSolutionModel,
  type PublishSolutionParamsModel,
} from '@tool/task/agent/tasks/publishSolution/publishSolution.models';
import { solutionPullRequest } from '@tool/task/agent/utils/solutionPullRequest/solutionPullRequest';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { runCommand } from '@tool/task/core/utils/runCommand/runCommand';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

// commit without running any hook, including ones the patch may have added
const COMMIT_ARGS = ['-c', 'core.hooksPath=/dev/null', 'commit', '--no-verify', '--quiet'];

// env rather than `-c user.name`, which GIT_AUTHOR_* in the caller's shell would override
const COMMIT_ENV = {
  GIT_AUTHOR_EMAIL: 'coding-agent@users.noreply.github.com',
  GIT_AUTHOR_NAME: 'coding-agent',
  GIT_COMMITTER_EMAIL: 'coding-agent@users.noreply.github.com',
  GIT_COMMITTER_NAME: 'coding-agent',
};

export const publishSolution = buildTask<PublishSolutionParamsModel, PublishSolutionModel>({
  description:
    'Push a solveIssue patch to a new branch and open a PR (draft if checks failed). ' +
    'Uses SERVER_GITHUB_REPO and GH_TOKEN. Never runs code from the patch.',

  name: PUBLISH_SOLUTION,

  prompts: [
    { key: 'issuePathname' },
    { key: 'solutionDir' },
    { defaultValue: ['main'], isOptional: true, key: 'baseBranch' },
  ],

  task: async ({ baseBranch = 'main', issuePathname, solutionDir }) => {
    if (!issuePathname || !solutionDir) {
      throw new InvalidArgumentError('issuePathname and solutionDir are required');
    }
    const { GH_TOKEN: token, SERVER_GITHUB_REPO: repo } = process.env;
    if (!token) throw new UninitializedError('GH_TOKEN');
    if (!repo) throw new UninitializedError('SERVER_GITHUB_REPO');

    const root = fromRoot();
    const readJson = (pathname: string): unknown =>
      JSON.parse(readFileSync(resolve(root, pathname), 'utf8'));
    const issue = readJson(issuePathname) as IssueModel;
    const solution = readJson(join(solutionDir, AGENT_SOLUTION_FILENAME)) as IssueSolutionModel;
    if (!Number.isInteger(issue.number)) throw new InvalidArgumentError('issue.number');
    const { body, isDraft, title } = solutionPullRequest({ issue, solution });
    const branch = `agent/issue-${issue.number}-${Date.now()}`;

    const worktree = mkdtempSync(join(tmpdir(), 'publish-solution-'));
    const run = async (
      command: string,
      args: Array<string>,
      options: { env?: Record<string, string>; input?: string; root?: string } = {},
    ): Promise<string> => {
      const { isSuccess, output, stdout } = await runCommand({
        args,
        command,
        isSilent: true,
        root: worktree,
        ...options,
      });
      if (!isSuccess) throw new Error(`${command} failed: ${output}`);
      return stdout.trim();
    };

    try {
      await run('git', ['worktree', 'add', '--quiet', '--detach', worktree, 'HEAD'], { root });
      await run('git', ['apply', '--index', resolve(root, solutionDir, AGENT_PATCH_FILENAME)]);
      await run('git', [...COMMIT_ARGS, '--file=-'], {
        env: COMMIT_ENV,
        input: `${title}\n\nCloses #${issue.number}\n`,
      });
      // pass the credential through env so it never shows up in process arguments
      const credentials = Buffer.from(`x-access-token:${token}`).toString('base64');
      await run(
        'git',
        ['push', '--quiet', `https://github.com/${repo}.git`, `HEAD:refs/heads/${branch}`],
        {
          env: {
            GIT_CONFIG_COUNT: '2',
            GIT_CONFIG_KEY_0: 'http.https://github.com/.extraheader',
            GIT_CONFIG_KEY_1: 'core.hooksPath',
            GIT_CONFIG_VALUE_0: `AUTHORIZATION: basic ${credentials}`,
            GIT_CONFIG_VALUE_1: '/dev/null',
          },
        },
      );
      const url = await run(
        'gh',
        [
          'pr',
          'create',
          ...['--repo', repo, '--base', baseBranch, '--head', branch],
          ...['--title', title, '--body-file', '-'],
          ...(isDraft ? ['--draft'] : []),
        ],
        { input: body },
      );
      const labels = `repos/${repo}/issues/${url.split('/').pop()}/labels`;
      await run('gh', ['api', labels, '--silent', '-f', `labels[]=${AGENT_LABEL}`]).catch(
        (e: unknown) => logger.warn(`could not add the "${AGENT_LABEL}" label: ${String(e)}`),
      );
      logger.info(`publishSolution: opened ${url}`);
      return { url };
    } finally {
      await runCommand({
        args: ['worktree', 'remove', '--force', worktree],
        command: 'git',
        isSilent: true,
        root,
      });
      rmSync(worktree, { force: true, recursive: true });
    }
  },
});
