import { waitFor } from '@lib/shared/core/utils/waitFor/waitFor';
import {
  WAIT_FOR_INTERVAL_DEFAULT_MILLISECONDS,
  WAIT_FOR_TIMEOUT_DEFAULT_MILLISECONDS,
} from '@lib/shared/core/utils/waitFor/waitFor.constants';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ waitFor });

describe(displayName, () => {
  beforeEach(() => {
    jest.useFakeTimers();
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  test.each([
    ['sync', () => jest.fn().mockReturnValueOnce(false).mockReturnValue(true)],
    ['async', () => jest.fn().mockResolvedValueOnce(false).mockResolvedValue(true)],
  ])('waits for a %s condition', async (_name, getCondition) => {
    const condition = getCondition();
    const result = waitFor({ condition });
    await jest.advanceTimersByTimeAsync(WAIT_FOR_INTERVAL_DEFAULT_MILLISECONDS);
    await expect(result).resolves.toBe(true);
    expect(condition).toHaveBeenCalledTimes(2);
  });

  test('gives up after the timeout', async () => {
    const result = waitFor({ condition: () => false });
    await jest.advanceTimersByTimeAsync(WAIT_FOR_TIMEOUT_DEFAULT_MILLISECONDS);
    await expect(result).resolves.toBe(false);
  });

  test('rejects when the condition fails', async () => {
    const condition = jest.fn().mockRejectedValue(new Error('failed'));
    await expect(waitFor({ condition })).rejects.toThrow('failed');
  });
});
