import { type ResourceClassModel } from '@lib/backend/resource/resource.models';
import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { PageInfo } from '@lib/model/resource/PageInfo/PageInfo';
import { type PageInfoModel } from '@lib/model/resource/PageInfo/PageInfo.models';
import {
  type PaginatableModel,
  type PaginatableParamsModel,
} from '@lib/model/resource/Paginatable/Paginatable.models';
import { type PartialArrayModel } from '@lib/shared/core/core.models';
export const Paginatable = <TType extends unknown>({
  name,
  Resource,
}: PaginatableParamsModel<TType>): ResourceClassModel<PaginatableModel<TType>> => {
  @withEntity({ name: `${name}Paginatable` })
  class PaginatableF implements PaginatableModel<TType> {
    @withField({ isArray: true, Resource })
    items!: PartialArrayModel<TType>;

    @withField({ isOptional: true })
    nextCursor?: string;

    @withField({ isOptional: true, Resource: () => PageInfo })
    pageInfo?: PageInfoModel;
  }
  return PaginatableF;
};
