import { type PositionModel } from '@lib/frontend/core/core.models';

export type ScrollBarPropsModel = {
  contentSize?: number;
  isHorizontal?: boolean;
  size?: number;
  value?: number;
  onScrollTo?(params: PositionModel & { isAnimated?: boolean }): void;
};
