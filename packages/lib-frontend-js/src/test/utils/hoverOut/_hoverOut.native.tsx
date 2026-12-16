import {
  type _HoverOutModel,
  type _HoverOutParamsModel,
} from '@lib/frontend/test/utils/hoverOut/_hoverOut.models';
import { fireEvent } from '@testing-library/react-native';

export const _hoverOut = (element: _HoverOutParamsModel): _HoverOutModel => {
  void fireEvent(element as never, 'pressOut');
};
