import { routesConfig as configBase } from '@lib/config/routes/routes.base';
import { HOME } from '@lib/frontend/core/core.constants';
import { EVENTS, MEMBERS } from '@lib/frontend/kfn/constants';
import { KfnEventsPage } from '@lib/frontend/kfn/pages/KfnEventsPage/KfnEventsPage';
import { KfnHomePage } from '@lib/frontend/kfn/pages/KfnHomePage/KfnHomePage';
import { KfnMembersPage } from '@lib/frontend/kfn/pages/KfnMembersPage/KfnMembersPage';
import { KFN } from '@lib/shared/kfn/constants';

export const routes = configBase
  .extend(() => ({
    routes: [
      {
        element: <KfnHomePage />,
        namespaces: [KFN],
        pathname: HOME,
        prerender: true,
      },

      {
        element: <KfnMembersPage />,
        icon: 'people',
        isNavigatable: true,
        namespaces: [KFN],
        pathname: MEMBERS,
        prerender: true,
      },

      {
        element: <KfnEventsPage />,
        icon: 'calendar',
        isNavigatable: true,
        namespaces: [KFN],
        pathname: EVENTS,
        prerender: true,
      },
    ],
  }))
  .config();
