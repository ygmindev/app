import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { issuePrompt } from '@tool/task/agent/utils/issuePrompt/issuePrompt';

const { displayName } = withTest({ issuePrompt });

describe(displayName, () => {
  const issue = { body: 'It crashes', number: 7, title: 'Crash on load' };

  test('includes the issue', () => {
    const result = issuePrompt({ issue });
    expect(result).toContain('<issue number="7">\n<title>Crash on load</title>\nIt crashes');
    expect(result).not.toContain('<errors>');
  });

  test('includes errors when retrying', () => {
    expect(issuePrompt({ error: 'TS2345', issue })).toContain('<errors>\nTS2345\n</errors>');
  });

  test('handles an empty body', () => {
    expect(issuePrompt({ issue: { ...issue, body: null } })).not.toContain('null');
  });
});
