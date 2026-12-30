import { _buildScheduler } from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler';
import { type _SchedulerStateModel } from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler.models';
import { type ScheduleModel } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler.models';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ _buildScheduler });

const SCHEDULE: ScheduleModel = {
  cron: '10 12 * * 1-5',
  timezone: 'America/New_York',
  workflow: 'test',
};

const createJob = jest.fn();

const createCtx = (now: string) => {
  let state: _SchedulerStateModel | null = null;
  let count = 0;
  const ctx = {
    clear: jest.fn(() => {
      state = null;
    }),
    date: { now: async (): Promise<number> => new Date(now).getTime() },
    genericSend: jest.fn(),
    get: async (): Promise<_SchedulerStateModel | null> => state,
    key: 'test',
    rand: { uuidv4: (): string => `token${(count += 1)}` },
    run: async (_name: string, fn: () => Promise<unknown>): Promise<unknown> => fn(),
    set: (_name: string, value: _SchedulerStateModel): void => {
      state = value;
    },
  };
  return { ctx, getState: () => state };
};

const call = async (
  handler: 'sync' | 'tick',
  ctx: unknown,
  input?: unknown,
  schedules: Array<ScheduleModel> = [SCHEDULE],
): Promise<void> => {
  const { object } = _buildScheduler({ createJob, schedules }) as unknown as {
    object: Record<string, (ctx: unknown, input?: unknown) => Promise<void>>;
  };
  return object[handler](ctx, input);
};

const toIso = (state: _SchedulerStateModel | null): string | undefined =>
  state ? new Date(state.next).toISOString() : undefined;

describe(displayName, () => {
  beforeEach(() => {
    createJob.mockReset();
    createJob.mockResolvedValue('id');
  });

  test('plans the next run in the timezone of the schedule, over weekends and DST', async () => {
    // a Friday after the run: DST starts on Sunday
    const { ctx, getState } = createCtx('2026-03-06T18:00:00Z');
    await call('sync', ctx);
    expect(toIso(getState())).toBe('2026-03-09T16:10:00.000Z');
    expect(ctx.genericSend).toHaveBeenCalledTimes(1);
    expect(ctx.genericSend.mock.calls[0][0]).toMatchObject({
      delay:
        new Date('2026-03-09T16:10:00Z').getTime() - new Date('2026-03-06T18:00:00Z').getTime(),
      key: 'test',
      method: 'tick',
      parameter: { token: 'token1' },
      service: 'scheduler',
    });
  });

  test('plans once when synced again, and again when the schedule changes', async () => {
    const { ctx } = createCtx('2026-03-10T10:00:00Z');
    await call('sync', ctx);
    await call('sync', ctx);
    expect(ctx.genericSend).toHaveBeenCalledTimes(1);
    await call('sync', ctx, undefined, [{ ...SCHEDULE, cron: '0 9 * * *' }]);
    expect(ctx.genericSend).toHaveBeenCalledTimes(2);

    // the tick of the previous schedule is still pending
    await call('tick', ctx, { token: 'token1' });
    expect(createJob).not.toHaveBeenCalled();
  });

  test('starts a job, and plans a later run even if it fires early', async () => {
    const { ctx, getState } = createCtx('2026-03-10T16:09:59Z');
    await call('sync', ctx);
    await call('tick', ctx, { token: 'token1' });
    expect(toIso(getState())).toBe('2026-03-11T16:10:00.000Z');
    expect(createJob).toHaveBeenCalledWith('test');
    expect(ctx.genericSend.mock.lastCall?.[0]).toMatchObject({
      key: 'id',
      method: 'run',
      parameter: { params: {} },
      service: 'test',
    });
  });

  test('keeps the schedule when a job cannot be created', async () => {
    createJob.mockRejectedValue(new Error('offline'));
    const { ctx, getState } = createCtx('2026-03-10T16:10:00Z');
    await call('sync', ctx);
    await expect(call('tick', ctx, { token: 'token1' })).rejects.toThrow('offline');
    expect(ctx.genericSend).toHaveBeenCalledTimes(2);
    expect(getState()?.token).toBe('token2');
  });

  test('stops when the schedule has been removed', async () => {
    const { ctx, getState } = createCtx('2026-03-10T10:00:00Z');
    await call('sync', ctx);
    await call('tick', ctx, { token: 'token1' }, []);
    expect(getState()).toBeNull();
    expect(createJob).not.toHaveBeenCalled();
    expect(ctx.genericSend).toHaveBeenCalledTimes(1);
  });
});
