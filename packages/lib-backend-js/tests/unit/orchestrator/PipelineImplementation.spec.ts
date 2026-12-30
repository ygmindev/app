import { PING_WORKFLOW } from '@lib/backend/dev/workflows/pingWorkflow/pingWorkflow.constants';
import { orchestratorConfig } from '@lib/config/orchestrator/orchestrator';
import { PipelineImplementation } from '@lib/model/orchestrator/Pipeline/PipelineImplementation/PipelineImplementation';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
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

  test('throws when a pipeline refers to an unknown workflow', async () => {
    const { workflows } = orchestratorConfig.params();
    jest.spyOn(orchestratorConfig, 'params').mockReturnValue({
      pipelines: [{ name: PING, workflows: ['unknownWorkflow'] }],
      tasks: {},
      workflows,
    });
    await expect(Container.get(PipelineImplementation).getMany()).rejects.toThrow(NotFoundError);
  });
});
