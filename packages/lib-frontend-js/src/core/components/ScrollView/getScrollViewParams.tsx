import { ScrollBar } from '@lib/frontend/core/components/ScrollBar/ScrollBar';
import { ScrollButton } from '@lib/frontend/core/components/ScrollButton/ScrollButton';
import {
  type _ScrollViewPropsModel,
  type _ScrollViewRefModel,
} from '@lib/frontend/core/components/ScrollView/_ScrollView.models';
import {
  SCROLL_EVENT_THROTTLE,
  SCROLL_TYPE,
} from '@lib/frontend/core/components/ScrollView/ScrollView.constants';
import { getViewParams as getViewParamsBase } from '@lib/frontend/core/components/View/getViewParams';
import { View } from '@lib/frontend/core/components/View/View';
import {
  type ChildrenPropsModel,
  type MeasureModel,
  type PositionModel,
  type RefPropsModel,
  type RSFCModel,
} from '@lib/frontend/core/core.models';
import { type ComposeComponentParamsModel } from '@lib/frontend/core/utils/composeComponent/composeComponent.models';
import { type StylePropsModel, type ViewStyleModel } from '@lib/frontend/style/style.models';
import { debounce } from '@lib/shared/core/utils/debounce/debounce';
import { partionObject } from '@lib/shared/core/utils/partionObject/partionObject';
import {
  Fragment,
  type ReactElement,
  type RefObject,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
} from 'react';
import {
  type NativeScrollEvent,
  type NativeSyntheticEvent,
  ScrollView,
  type ScrollViewInstance,
  type ScrollViewProps,
  StyleSheet,
} from 'react-native';

type ScrollOverlayRefModel = {
  setPosition(position: PositionModel): void;
};

type ScrollOverlayPropsModel = {
  isHorizontalVisible?: boolean;
  isVerticalVisible?: boolean;
  measure?: MeasureModel;
  measureContent?: MeasureModel;
  ref: RefObject<ScrollOverlayRefModel | null>;
  scrollType?: SCROLL_TYPE;
  onScrollTo(position: PositionModel & { isAnimated?: boolean }): void;
};

const ScrollOverlay = ({
  isHorizontalVisible,
  isVerticalVisible,
  measure,
  measureContent,
  onScrollTo,
  ref,
  scrollType,
}: ScrollOverlayPropsModel): ReactElement | null => {
  const [value, valueSet] = useState<PositionModel>();
  useImperativeHandle(ref, () => ({ setPosition: valueSet }));

  if (!isHorizontalVisible && !isVerticalVisible) return null;

  const ScrollComponent =
    (scrollType ?? SCROLL_TYPE.BAR) === SCROLL_TYPE.BAR ? ScrollBar : ScrollButton;

  return (
    <>
      {isHorizontalVisible && (
        <ScrollComponent
          contentSize={measureContent?.width}
          isHorizontal
          onScrollTo={onScrollTo}
          size={measure?.width}
          value={value?.x}
        />
      )}

      {isVerticalVisible && (
        <ScrollComponent
          contentSize={measureContent?.height}
          onScrollTo={onScrollTo}
          size={measure?.height}
          value={value?.y}
        />
      )}
    </>
  );
};

const viewParamsBase = getViewParamsBase();

export const getScrollViewParams = <
  TProps extends _ScrollViewPropsModel,
  TResult extends ScrollViewProps,
  TRef extends _ScrollViewRefModel,
>({
  Component = ScrollView as unknown as RSFCModel<TRef, TResult>,
  getProps,
  stylers,
}: Partial<
  ComposeComponentParamsModel<TProps, TResult, ViewStyleModel, TRef>
> = {}): ComposeComponentParamsModel<TProps, ChildrenPropsModel, ViewStyleModel, TRef> => ({
  Component: Fragment,

  getProps: (props, theme) => {
    const [stylesView, stylesContainer] = useMemo(
      () =>
        partionObject(
          StyleSheet.flatten(props.style) as Record<string, unknown>,
          (_, k) =>
            ['alignSelf', 'justifySelf', 'flex', 'width', 'height', 'overflow'].includes(k) ||
            k.startsWith('margin') ||
            k.startsWith('border') ||
            k.startsWith('background'),
        ),
      [props.style],
    );

    const [measure, measureSet] = useState<MeasureModel>();
    const [measureContent, measureContentSet] = useState<MeasureModel>();

    const overlayRef = useRef<ScrollOverlayRefModel>(null);
    const viewRef = useRef<ScrollViewInstance>(null);
    useImperativeHandle(
      props.ref,
      () =>
        ({
          scrollTo: ({ isAnimated, x, y }) =>
            viewRef.current?.scrollTo({ animated: isAnimated, x, y }),
        }) as TRef,
    );

    const isHorizontalScrollableVisibleF =
      props.isHorizontalScrollableVisible ??
      (props.isHorizontalScrollable && (measure?.width ?? 0) < (measureContent?.width ?? 0));

    const isVerticalScrollableVisibleF =
      props.isVerticalScrollableVisible ??
      (props.isVerticalScrollable && (measure?.height ?? 0) < (measureContent?.height ?? 0));

    const handleScroll = debounce(
      ({ nativeEvent }: NativeSyntheticEvent<NativeScrollEvent>) => {
        const { x, y } = nativeEvent.contentOffset;
        overlayRef.current?.setPosition({ x, y });
        props.onScroll?.({ x, y });
      },
      { duration: SCROLL_EVENT_THROTTLE, isLeading: true },
    );

    const customProps = getProps?.(props, theme);
    const isHorizontal = !!(customProps?.horizontal ?? props.isHorizontalScrollable);

    const propsF = {
      ...viewParamsBase.getProps?.(props, theme),
      ...customProps,
      alwaysBounceHorizontal: false,
      alwaysBounceVertical: false,
      contentContainerStyle: {
        ...stylesContainer,
        ...(isHorizontal ? undefined : { flexGrow: 1 }),
      },
      horizontal: isHorizontal,
      onContentSizeChange: (width, height) => measureContentSet({ height, width }),
      onLayout: ({
        nativeEvent: {
          layout: { height, width },
        },
      }) => {
        measureSet({ height, width });
        props.onMeasure?.({ height, width });
      },
      onMomentumScrollEnd: props.onScrollEnd ? () => props.onScrollEnd?.() : undefined,
      onScroll: handleScroll,
      onScrollEndDrag: props.onScrollEnd ? () => props.onScrollEnd?.() : undefined,
      ref: viewRef,
      scrollEnabled: true,
      scrollEventThrottle: SCROLL_EVENT_THROTTLE,
      scrollToOverflowEnabled: true,
      showsHorizontalScrollIndicator: false,
      showsVerticalScrollIndicator: false,
    } as TResult & RefPropsModel<TRef> & StylePropsModel;

    const handleScrollTo = (position: PositionModel & { isAnimated?: boolean }): void => {
      viewRef.current?.scrollTo({
        animated: position.isAnimated ?? true,
        x: position.x,
        y: position.y,
      });
    };

    return {
      children: (
        <View
          style={{
            display: 'flex',
            flex:
              stylesView.width || stylesView.height
                ? undefined
                : props.isVerticalScrollable
                  ? 1
                  : undefined,
            overflow: isHorizontal || props.isVerticalScrollable ? 'hidden' : undefined,
            position: 'relative',
            width: isHorizontal ? '100%' : undefined,
            ...stylesView,
          }}
          testID={process.env.NODE_ENV === 'production' ? undefined : props.testID}>
          <Component {...propsF} />

          <ScrollOverlay
            isHorizontalVisible={isHorizontalScrollableVisibleF}
            isVerticalVisible={isVerticalScrollableVisibleF}
            measure={measure}
            measureContent={measureContent}
            onScrollTo={handleScrollTo}
            ref={overlayRef}
            scrollType={props.scrollType}
          />
        </View>
      ),
    };
  },

  stylers,
});
