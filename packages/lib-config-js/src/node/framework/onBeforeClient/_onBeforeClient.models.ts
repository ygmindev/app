import type { PageContextClient } from 'vike/types';

import { type FrameworkRenderParamsModel } from '@lib/config/node/framework/framework.models';

export type _OnBeforeClientParamsModel = {
  render: (
    params: FrameworkRenderParamsModel & PageContextClient,
  ) => Promise<FrameworkRenderParamsModel & PageContextClient>;
};

export type _OnBeforeClientModel = (
  params: FrameworkRenderParamsModel & PageContextClient,
) => Promise<FrameworkRenderParamsModel & PageContextClient>;
