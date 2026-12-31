import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { JobImplementation } from '@lib/model/orchestrator/Job/JobImplementation/JobImplementation';
import {
  DATASET_JOB_NAME,
  DATASET_NAME,
  DATASET_RESOURCE_NAME,
} from '@lib/model/quant/Dataset/Dataset.constants';
import { Dataset } from '@lib/model/quant/Dataset/Dataset.entity';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { type DatasetImplementationModel } from '@lib/model/quant/Dataset/DatasetImplementation/DatasetImplementation.models';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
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

    // runs only this dataset: each one has its own workflow and job history
    const name = DATASET_JOB_NAME[dataset.name as DATASET_NAME];
    if (!name) throw new NotFoundError(`${DATASET_RESOURCE_NAME}: ${dataset.name}`);

    await Container.get(JobImplementation).create({ form: { name, type: JOB_TYPE.WORKFLOW } });
    return true;
  }
}
