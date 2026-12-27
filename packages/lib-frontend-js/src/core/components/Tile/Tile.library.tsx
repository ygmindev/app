import { Tile } from '@lib/frontend/core/components/Tile/Tile';
import { type TilePropsModel } from '@lib/frontend/core/components/Tile/Tile.models';
import { WrapperFixture } from '@lib/frontend/core/components/Wrapper/Wrapper.fixtures';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';

export const props: LibraryPropsModel<TilePropsModel> = {
  Component: Tile,
  defaultProps: {
    description: 'description',
    icon: 'personCircle',
    title: 'title',
  },
  variants: [
    {
      props: {
        children: <WrapperFixture />,
      },
    },
    {
      props: {
        children: <WrapperFixture />,
        onPress: () => undefined,
      },
    },
  ],
};
