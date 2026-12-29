import { getScrollViewParams } from '@lib/frontend/core/components/ScrollView/getScrollViewParams';
import {
  type _VirtualizedListPropsModel,
  type _VirtualizedListRefModel,
} from '@lib/frontend/core/components/VirtualizedList/_VirtualizedList.models';
import { type RSFCPropsModel } from '@lib/frontend/core/core.models';
import { useTheme } from '@lib/frontend/style/hooks/useTheme/useTheme';
import { type WithIdModel } from '@lib/shared/core/utils/withId/withId.models';
import { type ReactElement, useCallback, useMemo } from 'react';
import { useImperativeHandle, useRef } from 'react';
import { FlatList, type FlatListProps, type ScrollViewInstance } from 'react-native';

type _FlatListPropsModel<TType> = FlatListProps<TType> & {
  isVerticalScrollable?: boolean;
  maxHeight?: number;
};

const _FlatList = <TType extends WithIdModel>({
  horizontal,
  isVerticalScrollable,
  maxHeight,
  ref,
  ...props
}: RSFCPropsModel<_VirtualizedListRefModel, _FlatListPropsModel<TType>>): ReactElement<
  RSFCPropsModel<_VirtualizedListRefModel, _FlatListPropsModel<TType>>
> => {
  const flatListRef = useRef<FlatList>(null);

  useImperativeHandle(ref, () => ({
    scrollTo: (params: { animated?: boolean; x?: number; y?: number }) =>
      (flatListRef.current?.getScrollableNode() as ScrollViewInstance)?.scrollTo(params),
  }));
  return (
    <FlatList
      {...props}
      horizontal={horizontal}
      initialNumToRender={props.initialNumToRender ?? 10}
      maxToRenderPerBatch={props.maxToRenderPerBatch ?? 10}
      ref={flatListRef}
      style={{
        maxHeight,
        overflow: horizontal || isVerticalScrollable ? undefined : 'visible',
        width: horizontal ? '100%' : undefined,
      }}
      windowSize={props.windowSize ?? 3}
    />
  );
};

export const _VirtualizedList = <TType extends WithIdModel>({
  render,
  ...props
}: RSFCPropsModel<_VirtualizedListRefModel, _VirtualizedListPropsModel<TType>>): ReactElement<
  RSFCPropsModel<_VirtualizedListRefModel, _VirtualizedListPropsModel<TType>>
> => {
  const theme = useTheme();
  const viewParams = useMemo(
    () =>
      getScrollViewParams<
        Omit<_VirtualizedListPropsModel<WithIdModel>, 'render'> & {
          renderItem: FlatListProps<WithIdModel>['renderItem'];
        },
        _FlatListPropsModel<WithIdModel>,
        _VirtualizedListRefModel
      >({
        Component: _FlatList,
        getProps: ({
          divider,
          isHorizontal,
          items,
          itemSize,
          maxHeight,
          renderItem,
          scrollType: _scrollType,
          ...props
        }) => ({
          ...props,
          data: items,
          getItemLayout: itemSize
            ? (data, index) => ({ index, length: itemSize, offset: itemSize * index })
            : undefined,
          horizontal: isHorizontal,
          isHorizontalScrollable: isHorizontal,
          ItemSeparatorComponent: divider ? () => divider : undefined,
          keyExtractor: ({ id }) => id,
          maxHeight,
          onScroll: undefined,
          removeClippedSubviews: true,
          renderItem,
        }),
      }),
    [],
  );
  const { Component, getProps } = viewParams;
  const renderItem = useCallback(
    ({ index, item }: { index: number; item: WithIdModel }) => render(item as TType, index),
    [render],
  );
  return (
    <Component
      {...getProps?.(
        {
          ...props,
          renderItem,
        },
        theme,
      )}
    />
  );
};
