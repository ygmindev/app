import {
  type _PressModel,
  type _PressParamsModel,
} from '@lib/frontend/test/utils/press/_press.models';
import { fireEvent } from '@testing-library/react-native';

export const _press = (element: _PressParamsModel): _PressModel => {
  void fireEvent.press(element as never);
};
