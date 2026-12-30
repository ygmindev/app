import { PING_WORKFLOW } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.constants';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { getWorkflows } from '@lib/config/orchestrator/utils/getWorkflows/getWorkflows';
import { PipelineImplementation } from '@lib/model/orchestrator/Pipeline/PipelineImplementation/PipelineImplementation';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PING } from '@lib/shared/http/http.constants';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ PipelineImplementation });

describe(displayName, () => {
  afterEach(() => {
    jest.restoreAllMocks();
  });

  test('lists pipelines and their workflows with ids', async () => {
    const { result } = await Container.get(PipelineImplementation).getMany();
    expect(result?.items).toMatchObject([
      {
        _id: PING,
        name: PING,
        workflows: [{ _id: PING_WORKFLOW, name: PING_WORKFLOW, steps: [] }],
      },
    ]);
  });

  test('returns a workflow that is in several pipelines once', () => {
    const { pipelines, tasks } = orchestratorConfig.params();
    const [pipeline] = pipelines;
    jest
      .spyOn(orchestratorConfig, 'params')
      .mockReturnValue({ pipelines: [pipeline, { ...pipeline, name: 'other' }], tasks });
    expect(getWorkflows().map(({ name }) => name)).toStrictEqual([PING_WORKFLOW]);
  });
});
