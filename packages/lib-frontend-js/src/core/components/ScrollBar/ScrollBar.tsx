import { type ScrollBarPropsModel } from '@lib/frontend/core/components/ScrollBar/ScrollBar.models';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { useTheme } from '@lib/frontend/style/hooks/useTheme/useTheme';
import { THEME_COLOR, THEME_SIZE } from '@lib/frontend/style/style.constants';
import { SHAPE_POSITION } from '@lib/frontend/style/utils/styler/shapeStyler/shapeStyler.constants';
import { useRef } from 'react';
import { PanResponder, View } from 'react-native';

export const ScrollBar: LFCModel<ScrollBarPropsModel> = ({
  contentSize,
  isHorizontal,
  onScrollTo,
  size,
  value,
  ...props
}) => {
  const theme = useTheme();
  const { wrapperProps } = useLayoutStyles({ props });
  const opacity = theme.opaque[THEME_SIZE.SMALL];
  const { thickness } = theme.layout.scrollBar;

  const safeSize = size ?? 0;
  const safeContentSize = Math.max(contentSize ?? 1, safeSize, 1);
  const safeValue = value ?? 0;
  const sizeF = Math.max(safeSize ** 2 / safeContentSize, thickness * 2);
  const maxScrollable = safeContentSize - safeSize;
  const maxThumbTravel = safeSize - sizeF;
  const valueF = maxScrollable > 0 ? (safeValue / maxScrollable) * maxThumbTravel : 0;

  const stateRef = useRef({
    dragStartValue: 0,
    isHorizontal,
    maxScrollable,
    maxThumbTravel,
    onScrollTo,
    safeValue,
    sizeF,
    valueF,
  });
  stateRef.current = {
    dragStartValue: stateRef.current.dragStartValue,
    isHorizontal,
    maxScrollable,
    maxThumbTravel,
    onScrollTo,
    safeValue,
    sizeF,
    valueF,
  };

  const panResponder = useRef(
    PanResponder.create({
      onMoveShouldSetPanResponder: () => true,
      onPanResponderGrant: (event) => {
        event.preventDefault();
        const s = stateRef.current;
        if (s.maxScrollable <= 0 || s.maxThumbTravel <= 0) {
          return;
        }
        const location = s.isHorizontal ? event.nativeEvent.locationX : event.nativeEvent.locationY;
        const isOnThumb = location >= s.valueF && location <= s.valueF + s.sizeF;
        if (isOnThumb) {
          s.dragStartValue = s.safeValue;
        } else {
          const thumbPos = Math.min(Math.max(location - s.sizeF / 2, 0), s.maxThumbTravel);
          const next = (thumbPos / s.maxThumbTravel) * s.maxScrollable;
          s.dragStartValue = next;
          s.onScrollTo?.(
            s.isHorizontal ? { isAnimated: true, x: next } : { isAnimated: true, y: next },
          );
        }
      },
      onPanResponderMove: (_, gestureState) => {
        const s = stateRef.current;
        if (s.maxScrollable <= 0 || s.maxThumbTravel <= 0) {
          return;
        }
        const delta = s.isHorizontal ? gestureState.dx : gestureState.dy;
        const next = Math.min(
          Math.max(s.dragStartValue + (delta / s.maxThumbTravel) * s.maxScrollable, 0),
          s.maxScrollable,
        );
        s.onScrollTo?.(
          s.isHorizontal ? { isAnimated: false, x: next } : { isAnimated: false, y: next },
        );
      },
      onStartShouldSetPanResponder: () => true,
    }),
  ).current;

  return (
    <Wrapper
      {...wrapperProps}
      bottom={0}
      left={isHorizontal ? 0 : undefined}
      position={SHAPE_POSITION.ABSOLUTE}
      right={0}>
      <View
        {...panResponder.panHandlers}
        style={{ cursor: 'pointer', userSelect: 'none' } as Record<string, unknown>}>
        <Wrapper
          backgroundColor={theme.color.border}
          height={isHorizontal ? thickness : size}
          opacity={opacity}
          round
          top={isHorizontal ? undefined : 0}
          width={isHorizontal ? size : thickness}>
          <Wrapper
            backgroundColor={THEME_COLOR.PRIMARY}
            height={isHorizontal ? thickness : sizeF}
            left={isHorizontal ? valueF : undefined}
            position={SHAPE_POSITION.ABSOLUTE}
            round
            top={isHorizontal ? undefined : valueF}
            width={isHorizontal ? sizeF : thickness}
          />
        </Wrapper>
      </View>
    </Wrapper>
  );
};
