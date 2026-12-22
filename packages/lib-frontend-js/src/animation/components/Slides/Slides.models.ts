import { type WithIdModel } from '@lib/shared/core/utils/withId/withId.models';
import { type ReactElement } from 'react';

export type SlidesPropsModel = {
  current?: number;
  previous?: number;
  slides?: Array<{ element: ReactElement } & WithIdModel>;
};
