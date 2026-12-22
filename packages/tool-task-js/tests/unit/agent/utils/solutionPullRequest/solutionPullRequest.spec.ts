import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { solutionPullRequest } from '@tool/task/agent/utils/solutionPullRequest/solutionPullRequest';

const { displayName } = withTest({ solutionPullRequest });

describe(displayName, () => {
  const issue = { number: 7, title: 'Crash on load' };
  const solution = { isSuccess: true, model: 'provider/model' };

  test('opens a ready PR on success', () => {
    const { body, isDraft, title } = solutionPullRequest({ issue, solution });
    expect(isDraft).toStrictEqual(false);
    expect(title).toStrictEqual('fix: Crash on load');
    expect(body).toContain('Closes #7');
  });

  test('keeps a conventional title', () => {
    const { title } = solutionPullRequest({
      issue: { ...issue, title: 'feat(ui): add toggle' },
      solution,
    });
    expect(title).toStrictEqual('feat(ui): add toggle');
  });

  test('opens a draft with fenced errors on failure', () => {
    const { body, isDraft } = solutionPullRequest({
      issue,
      solution: { ...solution, error: 'bad ```` @someone', isSuccess: false },
    });
    expect(isDraft).toStrictEqual(true);
    expect(body).toContain("````text\nbad '''' @someone\n````");
  });
});
