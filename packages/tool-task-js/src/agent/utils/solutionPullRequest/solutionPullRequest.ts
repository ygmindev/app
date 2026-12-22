import {
  type SolutionPullRequestModel,
  type SolutionPullRequestParamsModel,
} from '@tool/task/agent/utils/solutionPullRequest/solutionPullRequest.models';

const TITLE_MAX_LENGTH = 100;
const CONVENTIONAL_TITLE =
  /^(build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)(\([^)]+\))?!?: \S/;

export const solutionPullRequest = ({
  issue,
  solution: { error, isSuccess, model },
}: SolutionPullRequestParamsModel): SolutionPullRequestModel => {
  const issueTitle = issue.title.replace(/\s+/g, ' ').trim();
  const title = CONVENTIONAL_TITLE.test(issueTitle) ? issueTitle : `fix: ${issueTitle}`;
  return {
    body: [
      '## Summary',
      '',
      `Closes #${issue.number}`,
      '',
      `Written by a coding agent (\`${model}\`). Review it as you would any untrusted change.`,
      '',
      '## Verification',
      '',
      isSuccess
        ? '`checkChanged --withTests=true` passed before this PR was opened.'
        : '**`checkChanged --withTests=true` still fails**, so this is a draft. Last output:',
      // drop backticks so the output cannot close the code fence
      ...(isSuccess ? [] : ['', '````text', (error ?? '').replaceAll('`', "'"), '````']),
    ].join('\n'),
    isDraft: !isSuccess,
    title: title.slice(0, TITLE_MAX_LENGTH).trim(),
  };
};
