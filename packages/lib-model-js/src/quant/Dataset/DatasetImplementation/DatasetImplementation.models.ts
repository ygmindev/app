import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { type EntityResourceImplementationModel } from '@lib/model/resource/EntityResource/EntityResourceImplementation/EntityResourceImplementation.models';
import { type IdInputModel } from '@lib/model/resource/IdInput/IdInput.models';

export type DatasetImplementationModel = EntityResourceImplementationModel<DatasetModel> & {
  runJob(input: IdInputModel): Promise<boolean>;
};
