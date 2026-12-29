import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { withIdInput } from '@lib/backend/resource/utils/withIdInput/withIdInput';
import { withQueryOutput } from '@lib/backend/resource/utils/withQueryOutput/withQueryOutput';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { DATASET_RESOURCE_NAME, DATASET_RUN_JOB } from '@lib/model/quant/Dataset/Dataset.constants';
import { Dataset } from '@lib/model/quant/Dataset/Dataset.entity';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { DatasetImplementation } from '@lib/model/quant/Dataset/DatasetImplementation/DatasetImplementation';
import { type DatasetImplementationModel } from '@lib/model/quant/Dataset/DatasetImplementation/DatasetImplementation.models';
import { type DatasetResolverModel } from '@lib/model/quant/Dataset/DatasetResolver/DatasetResolver.models';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';
import { withInject } from '@lib/shared/core/utils/withInject/withInject';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withContainer()
@withResolver({ Resource: () => Dataset })
export class DatasetResolver
  extends createEntityResourceResolver<DatasetModel>({
    access: { read: ACCESS_LEVEL.PUBLIC },
    name: DATASET_RESOURCE_NAME,
    Resource: () => Dataset,
    ResourceImplementation: DatasetImplementation,
  })
  implements DatasetResolverModel
{
  @withInject(DatasetImplementation)
  protected datasetImplementation!: DatasetImplementationModel;

  @withQueryOutput({
    access: ACCESS_LEVEL.PROTECTED,
    name: DATASET_RUN_JOB,
    type: DATA_TYPE.BOOLEAN,
  })
  async runJob(
    @withIdInput()
    input: IdInputModel,
  ): Promise<boolean> {
    return this.datasetImplementation.runJob(input);
  }
}
