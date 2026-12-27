import { type TitlePropsModel } from '@lib/frontend/core/components/Title/Title.models';
import { type WrapperPropsModel } from '@lib/frontend/core/components/Wrapper/Wrapper.models';
import { type ChildrenPropsModel } from '@lib/frontend/core/core.models';

export type TilePropsModel = TitlePropsModel &
  ChildrenPropsModel &
  Pick<WrapperPropsModel, 'onPress'>;
