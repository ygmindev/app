import { SCROLL_TYPE } from '@lib/frontend/core/components/ScrollView/ScrollView.constants';
import { Text } from '@lib/frontend/core/components/Text/Text';
import { VirtualizedList } from '@lib/frontend/core/components/VirtualizedList/VirtualizedList';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCPropsModel } from '@lib/frontend/core/core.models';
import { LIBRARY_MAX_CHARS } from '@lib/frontend/library/components/Library/Library.constants';
import { type LibraryPropsModel } from '@lib/frontend/library/components/Library/Library.models';
import { type LibraryVariantModel } from '@lib/frontend/library/library.models';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { THEME_SIZE } from '@lib/frontend/style/style.constants';
import { FONT_STYLE } from '@lib/frontend/style/utils/styler/fontStyler/fontStyler.constants';
import { groupBy } from '@lib/shared/core/utils/groupBy/groupBy';
import { isArray } from '@lib/shared/core/utils/isArray/isArray';
import { stringify } from '@lib/shared/core/utils/stringify/stringify';
import { withId } from '@lib/shared/core/utils/withId/withId';
import { type WithIdModel } from '@lib/shared/core/utils/withId/withId.models';
import isFunction from 'lodash/isFunction';
import isPlainObject from 'lodash/isPlainObject';
import keys from 'lodash/keys';
import map from 'lodash/map';
import mapValues from 'lodash/mapValues';
import toString from 'lodash/toString';
import {
  type Attributes,
  type ComponentType,
  createElement,
  isValidElement,
  type ReactElement,
  useMemo,
} from 'react';

export const Library = <TType extends unknown>({
  Component,
  defaultProps,
  minWidth,
  Renderer,
  title,
  variants,
  ...props
}: LFCPropsModel<LibraryPropsModel<TType>>): ReactElement<
  LFCPropsModel<LibraryPropsModel<TType>>
> => {
  const { wrapperProps } = useLayoutStyles({ props });

  const categories = useMemo(
    () =>
      groupBy(
        withId([{ category: 'default', props: defaultProps }, ...(variants ?? [])]),
        ({ category, props }) => category || keys(props).join(', '),
        { isSort: false },
      ),
    [variants],
  );

  const typeToString = (value: unknown): string => {
    const v = isArray(value)
      ? `[${value.map(typeToString).join(', ')}]`
      : isValidElement(value)
        ? 'Element'
        : isFunction(value)
          ? (value?.prototype as { isReactComponent: boolean })?.isReactComponent ||
            toString(value).includes('return React.createElement')
            ? 'Element'
            : 'function'
          : isPlainObject(value)
            ? stringify(mapValues(value as object, typeToString))
            : toString(value);
    return v.length <= LIBRARY_MAX_CHARS ? v : `${v.slice(0, LIBRARY_MAX_CHARS)} ...`;
  };

  return (
    <Wrapper
      {...wrapperProps}
      flex
      isVerticalScrollable
      p
      s>
      {map(categories, (v, k) => (
        <Wrapper
          key={toString(k)}
          p
          s>
          {k && <Text fontStyle={FONT_STYLE.TITLE}>{k}</Text>}

          <VirtualizedList
            isHorizontal
            items={v}
            render={({
              id,
              name: variantName,
              props: variantProps,
            }: LibraryVariantModel<TType> & WithIdModel<string>) => {
              const propsF = { ...(defaultProps as object), ...variantProps } as TType;
              const element = createElement(Component as ComponentType, propsF as Attributes);
              return (
                <Wrapper
                  key={id}
                  pBottom
                  s={THEME_SIZE.SMALL}
                  shrink={false}>
                  <Wrapper
                    border
                    isHorizontalScrollable
                    isVerticalScrollable
                    minWidth={minWidth}
                    p
                    round
                    s={THEME_SIZE.SMALL}>
                    {variantName && <Text>{variantName}</Text>}

                    {Renderer ? (
                      <Renderer
                        element={element as ReactElement<TType>}
                        props={propsF}
                      />
                    ) : (
                      element
                    )}
                  </Wrapper>

                  <Wrapper
                    isAlign
                    isRow>
                    {map(variantProps as object, (v, k) => (
                      <Wrapper key={k}>
                        <Text
                          fontSize={THEME_SIZE.SMALL}
                          isBold>
                          {k}
                        </Text>

                        <Text fontSize={THEME_SIZE.SMALL}>{typeToString(v)}</Text>
                      </Wrapper>
                    ))}
                  </Wrapper>
                </Wrapper>
              );
            }}
            s
            scrollType={SCROLL_TYPE.BUTTON}
          />
        </Wrapper>
      ))}
    </Wrapper>
  );
};
