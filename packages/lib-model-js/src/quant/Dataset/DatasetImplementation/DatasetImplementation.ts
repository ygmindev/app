import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { DATASET_RESOURCE_NAME } from '@lib/model/quant/Dataset/Dataset.constants';
import { Dataset } from '@lib/model/quant/Dataset/Dataset.entity';
import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { type DatasetImplementationModel } from '@lib/model/quant/Dataset/DatasetImplementation/DatasetImplementation.models';

@withContainer()
export class DatasetImplementation
  extends createEntityResourceImplementation<DatasetModel>({
    name: DATASET_RESOURCE_NAME,
    Resource: Dataset,
  })
  implements DatasetImplementationModel {}
