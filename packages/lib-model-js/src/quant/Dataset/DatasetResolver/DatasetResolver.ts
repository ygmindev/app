import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { DATASET_RESOURCE_NAME } from '@lib/model/quant/Dataset/Dataset.constants';
import { Dataset } from '@lib/model/quant/Dataset/Dataset.entity';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { DatasetImplementation } from '@lib/model/quant/Dataset/DatasetImplementation/DatasetImplementation';
import { type DatasetResolverModel } from '@lib/model/quant/Dataset/DatasetResolver/DatasetResolver.models';

@withContainer()
@withResolver({ Resource: () => Dataset })
export class DatasetResolver
  extends createEntityResourceResolver<DatasetModel>({
    access: { default: ACCESS_LEVEL.PUBLIC },
    name: DATASET_RESOURCE_NAME,
    Resource: () => Dataset,
    ResourceImplementation: DatasetImplementation,
  })
  implements DatasetResolverModel {}
