import { PING_WORKFLOW } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.constants';
import { JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import { JobImplementation } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation';
import { WorkflowImplementation } from '@lib/model/orchestrator/Workflow/WorkflowImplementation/WorkflowImplementation';
import { DATASET_JOB_NAME, DATASET_NAME } from '@lib/model/quant/Dataset/Dataset.constants';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ WorkflowImplementation });

describe(displayName, () => {
  const created = new Date('2026-12-30T17:10:00Z');
  const treasury = DATASET_JOB_NAME[DATASET_NAME.TREASURY];
  const getMany = jest.fn();

  beforeAll(() => {
    jest.spyOn(Container.get(JobImplementation), 'getMany').mockImplementation(getMany);
  });

  beforeEach(() => {
    getMany.mockReset();
    getMany.mockImplementation(async ({ filter }) => ({
      result: {
        items: filter.some(({ value }: { value: unknown }) => value === treasury)
          ? [{ created, status: JOB_STATUS.SUCCESS }]
          : [],
      },
    }));
  });

  afterAll(() => {
    jest.restoreAllMocks();
  });

  test('lists workflows with their schedule and last run', async () => {
    const { result } = await Container.get(WorkflowImplementation).getMany();
    const [ping, ...datasets] = result?.items ?? [];
    expect(ping).toMatchObject({ _id: PING_WORKFLOW, name: PING_WORKFLOW, steps: [] });
    expect(ping.lastRunAt).toBeUndefined();
    expect(datasets.map(({ _id }) => _id).sort()).toStrictEqual(
      Object.values(DATASET_JOB_NAME).sort(),
    );
    const treasuryWorkflow = datasets.find(({ _id }) => _id === treasury);
    const sofrWorkflow = datasets.find(({ _id }) => _id === DATASET_JOB_NAME[DATASET_NAME.SOFR]);
    expect(treasuryWorkflow).toMatchObject({
      _id: treasury,
      lastRunAt: created,
      lastRunStatus: JOB_STATUS.SUCCESS,
      schedule: { cron: '10 12 * * 1-5', timezone: 'America/New_York' },
    });
    expect(sofrWorkflow?.lastRunAt).toBeUndefined();
  });

  test('only looks up the runs of the workflow it gets', async () => {
    const { result } = await Container.get(WorkflowImplementation).get({
      filter: [{ field: 'name', value: treasury }],
    });
    expect(result?.lastRunStatus).toBe(JOB_STATUS.SUCCESS);
    expect(getMany).toHaveBeenCalledTimes(1);
  });
});
