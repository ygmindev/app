import { type DatasetModel } from '@lib/model/quant/Dataset/Dataset.models';
import { type EntityResourceImplementationModel } from '@lib/model/resource/EntityResource/EntityResourceImplementation/EntityResourceImplementation.models';

export type DatasetImplementationModel = EntityResourceImplementationModel<DatasetModel>;
