import {
  type _HoverInModel,
  type _HoverInParamsModel,
} from '@lib/frontend/test/utils/hoverIn/_hoverIn.models';
import { fireEvent } from '@testing-library/react-native';

export const _hoverIn = (element: _HoverInParamsModel): _HoverInModel => {
  void fireEvent(element as never, 'pressIn');
};
