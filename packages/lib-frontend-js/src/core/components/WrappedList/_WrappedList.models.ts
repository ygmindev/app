import { type ReactElement } from 'react';

export type _WrappedListPropsModel<TType extends unknown> = {
  data?: Array<TType>;

  margin: number;

  element(item: TType): ReactElement;
};
