import { routesConfig as configBase } from '@lib/config/routes/routes.base';
import { getComponentDisplayName } from '@lib/frontend/core/utils/getComponentDisplayName/getComponentDisplayName';
import { Library } from '@lib/frontend/library/components/Library/Library';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { LIBRARY, LIBRARY_PROPS } from '@lib/frontend/library/library.constants';
import { JOBS } from '@lib/frontend/orchestrator/orchestrator.constants';
import { JobsPage } from '@lib/frontend/orchestrator/pages/JobsPage/JobsPage';
import { DatasetDetailsPage } from '@lib/frontend/quant/pages/DatasetDetailsPage/DatasetDetailsPage';
import { DatasetPage } from '@lib/frontend/quant/pages/DatasetPage/DatasetPage';
import { DATASETS } from '@lib/frontend/quant/quant.constants';
import { ROUTE_NAVIGATION, ROUTE_TRANSITION } from '@lib/frontend/route/route.constants';
import { trimPathname } from '@lib/frontend/route/utils/trimPathname/trimPathname';
import { type ComponentType } from 'react';

export const routesConfig = configBase.extend(() => ({
  routes: [
    {
      navigation: ROUTE_NAVIGATION.NAVIGATION,
      pathname: '/',
      routes: [
        {
          element: <JobsPage />,
          icon: 'play',
          isNavigatable: true,
          pathname: JOBS,
          title: 'Jobs',
        },
        {
          element: <DatasetPage />,
          icon: 'database',
          isNavigatable: true,
          pathname: DATASETS,
          title: 'Dataset',
        },
        {
          element: <DatasetDetailsPage />,
          header: true,
          pathname: `${DATASETS}/:id`,
          previous: DATASETS,
          title: 'Dataset',
          transition: ROUTE_TRANSITION.SLIDE,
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
    },
  ],
}));
