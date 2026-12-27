import { routesConfig as configBase } from '@lib/config/routes/routes.base';
import { getComponentDisplayName } from '@lib/frontend/core/utils/getComponentDisplayName/getComponentDisplayName';
import { Library } from '@lib/frontend/library/components/Library/Library';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { LIBRARY, LIBRARY_PROPS } from '@lib/frontend/library/library.constants';
import { DatasetTable } from '@lib/frontend/quant/containers/DatasetTable/DatasetTable';
import { ROUTE_NAVIGATION } from '@lib/frontend/route/route.constants';
import { trimPathname } from '@lib/frontend/route/utils/trimPathname/trimPathname';
import { type ComponentType } from 'react';

export const routesConfig = configBase.extend(() => ({
  routes: [
    {
      element: <DatasetTable />,
      icon: 'database',
      isNavigatable: true,
      pathname: 'dataset',
      title: 'Dataset',
    },
    {
      icon: 'book',
      isNavigatable: true,
      navigation: ROUTE_NAVIGATION.TAB,
      pathname: LIBRARY,
      routes: LIBRARY_PROPS.map((props) => {
        const id = (props.title =
          props.title ?? getComponentDisplayName(props.Component as ComponentType));
        return {
          category: props.category,
          element: <Library<unknown> {...(props as LibraryPropsModel<unknown>)} />,
          isNavigatable: true,
          pathname: trimPathname(id),
          prerender: true,
          title: id,
        };
      }),
      title: ({ t }) => t('developer:library'),
    },
  ],
}));
