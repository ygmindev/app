import {
  type _ScrollModel,
  type _ScrollParamsModel,
} from '@lib/frontend/test/utils/scroll/_scroll.models';
import { fireEvent } from '@testing-library/react-native';

export const _scroll = ({ element, position }: _ScrollParamsModel): _ScrollModel => {
  void fireEvent.scroll(element as never, {
    nativeEvent: { contentOffset: position },
  });
};
