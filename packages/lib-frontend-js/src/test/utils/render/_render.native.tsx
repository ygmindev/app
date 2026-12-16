import {
  type _RenderModel,
  type _RenderParamsModel,
} from '@lib/frontend/test/utils/render/_render.models';
import { render } from '@testing-library/react-native';
import { type ReactElement } from 'react';

export const _render = ({ element, Wrapper }: _RenderParamsModel): _RenderModel => {
  const rendered = Promise.resolve(render(element, { wrapper: Wrapper }));
  return {
    findByTestId: async (testId: string) =>
      (await rendered).findByTestId(testId) as unknown as ReactElement,
    findByText: async (text: string) =>
      (await rendered).findByText(text) as unknown as ReactElement,
    unmount: () => {
      void rendered.then((r) => r.unmount());
    },
  };
};
