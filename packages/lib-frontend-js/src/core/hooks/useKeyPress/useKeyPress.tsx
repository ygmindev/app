import {
  type UseKeyPressModel,
  type UseKeyPressParamsModel,
} from '@lib/frontend/core/hooks/useKeyPress/useKeyPress.models';
import { TEXT_INPUT_KEY } from '@lib/frontend/data/components/TextInput/TextInput.constants';
import { useEffect, useRef } from 'react';

export const useKeyPress = (params: UseKeyPressParamsModel): UseKeyPressModel => {
  const paramsRef = useRef(params);
  paramsRef.current = params;

  useEffect(() => {
    const handler = (e: KeyboardEvent): void => {
      switch (e.key) {
        case 'ArrowDown':
          return paramsRef.current(TEXT_INPUT_KEY.LEFT);
        case 'ArrowLeft':
          return paramsRef.current(TEXT_INPUT_KEY.LEFT);
        case 'ArrowRight':
          return paramsRef.current(TEXT_INPUT_KEY.RIGHT);
        case 'ArrowUp':
          return paramsRef.current(TEXT_INPUT_KEY.UP);
        case 'Backspace':
          return paramsRef.current(TEXT_INPUT_KEY.REMOVE);
        case 'Escape':
          return paramsRef.current(TEXT_INPUT_KEY.ESCAPE);
        default:
          return;
      }
    };
    window.addEventListener('keydown', handler);
    return () => {
      window.removeEventListener('keydown', handler);
    };
  }, []);
};
