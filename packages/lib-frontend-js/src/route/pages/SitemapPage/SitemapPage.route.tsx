import { SITE_MAP } from '@lib/frontend/route/pages/route.constants';
import { SitemapPage } from '@lib/frontend/route/pages/SitemapPage/SitemapPage';
import { type RouteModel } from '@lib/frontend/route/route.models';

export const sitemapRoute: RouteModel = {
  element: <SitemapPage routes={[]} />,
  pathname: SITE_MAP,
};
