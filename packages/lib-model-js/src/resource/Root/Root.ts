import { type ResourceClassModel } from '@lib/backend/resource/resource.models';
import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { type RootModel, type RootParamsModel } from '@lib/model/resource/Root/Root.models';
import { type PartialModel } from '@lib/shared/core/core.models';

export const Root = <TRoot = undefined>({
  name,
  RootResource,
}: RootParamsModel<TRoot>): ResourceClassModel<RootModel<TRoot>> | undefined => {
  if (RootResource) {
    @withEntity({ name: `${name}Root` })
    class RootF implements RootModel<TRoot> {
      @withField({ isOptional: true, Resource: RootResource })
      root?: PartialModel<TRoot>;
    }
    return RootF;
  }
  return undefined;
};
