import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { Environment } from '@lib/backend/environment/utils/Environment/Environment';
import { dispatchWorkflow } from '@lib/backend/github/utils/dispatchWorkflow/dispatchWorkflow';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import {
  DATASET_JOB_NAME,
  DATASET_JOB_REF,
  DATASET_JOB_WORKFLOW,
  DATASET_RESOURCE_NAME,
} from '@lib/model/quant/Dataset/Dataset.constants';
import { Dataset } from '@lib/model/quant/Dataset/Dataset.entity';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { type DatasetImplementationModel } from '@lib/model/quant/Dataset/DatasetImplementation/DatasetImplementation.models';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
import { UninitializedError } from '@lib/shared/core/errors/UninitializedError/UninitializedError';
import { Container } from '@lib/shared/core/utils/Container/Container';

@withContainer()
export class DatasetImplementation
  extends createEntityResourceImplementation<DatasetModel>({
    name: DATASET_RESOURCE_NAME,
    Resource: Dataset,
  })
  implements DatasetImplementationModel
{
  async runJob(input: IdInputModel): Promise<boolean> {
    const { result: dataset } = await this.get({ id: input.id });
    if (!dataset) throw new NotFoundError(DATASET_RESOURCE_NAME);

    const { SERVER_GITHUB_REPO: repo, SERVER_GITHUB_TOKEN: token } =
      Container.get(Environment).variables;
    if (!repo) throw new UninitializedError('SERVER_GITHUB_REPO');
    if (!token) throw new UninitializedError('SERVER_GITHUB_TOKEN');

    await dispatchWorkflow({
      inputs: { jobs: DATASET_JOB_NAME },
      ref: DATASET_JOB_REF,
      repo,
      token,
      workflow: DATASET_JOB_WORKFLOW,
    });
    return true;
  }
}
