import { Appearable } from '@lib/frontend/animation/components/Appearable/Appearable';
import { Rotatable } from '@lib/frontend/animation/components/Rotatable/Rotatable';
import { Skeleton } from '@lib/frontend/animation/components/Skeleton/Skeleton';
import { AsyncText } from '@lib/frontend/core/components/AsyncText/AsyncText';
import { Button } from '@lib/frontend/core/components/Button/Button';
import { BUTTON_TYPE } from '@lib/frontend/core/components/Button/Button.constants';
import { Icon } from '@lib/frontend/core/components/Icon/Icon';
import { ScrollBar } from '@lib/frontend/core/components/ScrollBar/ScrollBar';
import { type ScrollBarPropsModel } from '@lib/frontend/core/components/ScrollBar/ScrollBar.models';
import { Text } from '@lib/frontend/core/components/Text/Text';
import { TEXT_CASING } from '@lib/frontend/core/components/Text/Text.constants';
import { VirtualizedList } from '@lib/frontend/core/components/VirtualizedList/VirtualizedList';
import { type VirtualizedListRefModel } from '@lib/frontend/core/components/VirtualizedList/VirtualizedList.models';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type WrapperRefModel } from '@lib/frontend/core/components/Wrapper/Wrapper.models';
import { DIRECTION, ELEMENT_STATE } from '@lib/frontend/core/core.constants';
import { type PositionModel, type RLFCPropsModel } from '@lib/frontend/core/core.models';
import { CheckboxInput } from '@lib/frontend/data/components/CheckboxInput/CheckboxInput';
import {
  TABLE_CELL_WIDTH_DEFAULT,
  TABLE_COMPONENT_ID_FROZEN_ROWS_LIST,
  TABLE_COMPONENT_ID_HEADERS_WRAPPER,
  TABLE_COMPONENT_ID_ROWS_LIST,
  TABLE_COMPONENT_ID_ROWS_WRAPPER,
} from '@lib/frontend/data/components/Table/Table.constants';
import {
  type TablePropsModel,
  type TableRefModel,
} from '@lib/frontend/data/components/Table/Table.models';
import { type FormErrorModel } from '@lib/frontend/data/data.models';
import { useTable } from '@lib/frontend/data/hooks/useTable/useTable';
import { TABLE_SELECT_TYPE } from '@lib/frontend/data/hooks/useTable/useTable.constants';
import {
  type TableHeaderModel,
  type TableRowModel,
  type TableSortModel,
} from '@lib/frontend/data/hooks/useTable/useTable.models';
import { useValidator } from '@lib/frontend/data/hooks/useValidator/useValidator';
import { useTranslation } from '@lib/frontend/locale/hooks/useTranslation/useTranslation';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { useTheme } from '@lib/frontend/style/hooks/useTheme/useTheme';
import {
  THEME_COLOR,
  THEME_COLOR_MORE,
  THEME_ROLE,
  THEME_SIZE,
} from '@lib/frontend/style/style.constants';
import { palette } from '@lib/frontend/style/utils/palette/palette';
import { FLEX_JUSTIFY } from '@lib/frontend/style/utils/styler/flexStyler/flexStyler.constants';
import { FONT_ALIGN } from '@lib/frontend/style/utils/styler/fontStyler/fontStyler.constants';
import { SHAPE_POSITION } from '@lib/frontend/style/utils/styler/shapeStyler/shapeStyler.constants';
import { type StringKeyModel } from '@lib/shared/core/core.models';
import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { getValue } from '@lib/shared/core/utils/getValue/getValue';
import { isEmpty } from '@lib/shared/core/utils/isEmpty/isEmpty';
import { stringify } from '@lib/shared/core/utils/stringify/stringify';
import { updateArray } from '@lib/shared/core/utils/updateArray/updateArray';
import cloneDeep from 'lodash/cloneDeep';
import isNil from 'lodash/isNil';
import partition from 'lodash/partition';
import remove from 'lodash/remove';
import {
  cloneElement,
  type ReactElement,
  type ReactNode,
  type RefObject,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
} from 'react';

type TableScrollBarRefModel = {
  setValue(value: number): void;
};

// keeps the scroll position in its own state, so scrolling does not render the whole table
const TableScrollBar = ({
  ref,
  ...props
}: Pick<ScrollBarPropsModel, 'contentSize' | 'onScrollTo' | 'size'> & {
  ref: RefObject<TableScrollBarRefModel | null>;
}): ReactElement => {
  const theme = useTheme();
  const [value, valueSet] = useState<number>(0);
  useImperativeHandle(ref, () => ({ setValue: valueSet }));
  return (
    <Wrapper
      height={props.size}
      position={SHAPE_POSITION.ABSOLUTE}
      right={0}
      top={0}
      width={theme.layout.scrollBar.thickness}
      zIndex>
      <ScrollBar
        {...props}
        value={value}
      />
    </Wrapper>
  );
};

export const Table = <TType,>({
  columns,
  data,
  elementState,
  emptyCell = '-',
  emptyElement,
  idField,
  isFullWidth = true,
  isHeadless,
  isRemovable,
  isStickyHeaders = true,
  onChange,
  onRemove,
  onRowPress,
  onSelect,
  ref,
  rowHeight,
  select,
  sorting,
  validators,
  ...props
}: RLFCPropsModel<TableRefModel<TType>, TablePropsModel<TType>>): ReactElement<
  RLFCPropsModel<TableRefModel<TType>, TablePropsModel<TType>>
> => {
  const { t } = useTranslation();
  const theme = useTheme();
  const { wrapperProps } = useLayoutStyles({ props });
  const [hoveredRowId, hoveredRowIdSet] = useState<string>();
  const [selected, selectedSet] = useState<Record<string, true>>({});

  const isScrolling = useRef<boolean>(false);
  const headersWrapperRef = useRef<WrapperRefModel>(null);
  const rowsListRef = useRef<VirtualizedListRefModel>(null);
  const rowsListFrozenRef = useRef<VirtualizedListRefModel>(null);
  const rowsWrapperRef = useRef<WrapperRefModel>(null);
  const scrollBarRef = useRef<TableScrollBarRefModel>(null);
  const [rowsAreaHeight, rowsAreaHeightSet] = useState<number>();

  const columnsF = useMemo<TablePropsModel<TType>['columns']>(
    () =>
      filterNil([
        ...(columns ?? []),

        isRemovable && {
          id: 'remove' as StringKeyModel<TType>,
          isFilterDisabled: false,
          isFrozen: true,
          label: '',
          renderer: ({ index }) => (
            <Button
              color={THEME_COLOR.ERROR}
              confirmMessage={t('core:confirmRemove')}
              icon="trash"
              onPress={() => handleRemove?.(index)}
              size={THEME_SIZE.SMALL}
              type={BUTTON_TYPE.INVISIBLE}
            />
          ),
          width: theme.shape.size[THEME_SIZE.SMALL],
        },

        select && {
          headerRenderer:
            select === TABLE_SELECT_TYPE.MULTIPLE
              ? () => {
                  const isAllSelected = Boolean(
                    data?.length && data.every((row) => selected[row[idField] as string]),
                  );
                  return (
                    <Wrapper
                      flex
                      isCenter>
                      <CheckboxInput
                        isCenter
                        onChange={(v) => {
                          const selectedNew: Record<string, true> = {};
                          if (v && data) {
                            for (const row of data) {
                              selectedNew[row[idField] as string] = true;
                            }
                          }
                          selectedSet(selectedNew);
                          onSelect?.(v ? data : []);
                        }}
                        value={isAllSelected}
                      />
                    </Wrapper>
                  );
                }
              : undefined,
          id: 'select' as StringKeyModel<TType>,
          isFilterDisabled: false,
          isFrozen: true,
          label: '',
          renderer: ({ id }) => (
            <CheckboxInput
              isCenter
              onChange={(v) => {
                if (select === TABLE_SELECT_TYPE.SINGLE) {
                  selectedSet({ [id]: true });
                } else {
                  const selectedNew = cloneDeep(selected);
                  if (v) {
                    selectedNew[id] = true;
                  } else {
                    delete selectedNew[id];
                  }
                  selectedSet(selectedNew);
                  onSelect && onSelect(data?.filter((row) => selectedNew[row[idField] as string]));
                }
              }}
              value={selected[id] ?? false}
            />
          ),
          width: theme.shape.size[THEME_SIZE.SMALL],
        },
      ]),
    [columns, data, idField, isRemovable, onSelect, select, selected],
  );

  const [sortingF, sortingSet] = useState<Array<TableSortModel<TType>>>(sorting ?? []);
  const { headers, rows } = useTable({
    columns: columnsF,
    data,
    idField,
    sorting: sortingF,
  });
  const validate = useValidator();
  const [errors, errorsSet] = useState<Record<string, FormErrorModel<TType>>>();

  useImperativeHandle(ref, () => ({
    remove: handleRemove,
    select: () => selectedSet({}),
    validate: () => {
      if (rows && validators) {
        const errorsF = rows.reduce((result, row) => {
          const rowErrors = validate({ data: row.value, validators });
          return rowErrors ? { ...result, [row.id]: rowErrors } : result;
        }, {});
        errorsSet(errorsF);
        return isEmpty(errorsF);
      }
      return true;
    },
  }));

  const handleRemove = onChange
    ? (i: number) => {
        const newValue = cloneDeep(data);
        if (onRemove) {
          const row = newValue?.[i];
          row && void onRemove(row);
        }
        newValue?.splice(i, 1);
        onChange(newValue);
      }
    : undefined;

  const [headersFrozen, headersUnfrozen] = useMemo<
    [Array<TableHeaderModel<TType>>, Array<TableHeaderModel<TType>>]
  >(() => partition(headers, (v) => v.isFrozen), [headers]);

  const renderHeader = ({
    align,
    headerRenderer,
    id,
    isHidden,
    label,
    width,
  }: TableHeaderModel<TType>): ReactNode => {
    if (isHidden) {
      return null;
    }
    const sortIndex = sortingF.findIndex((v) => v.id === id);
    const isSorted = sortIndex >= 0 && !!sortingF[sortIndex];
    return (
      <Wrapper
        height={theme.shape.size[THEME_SIZE.SMALL]}
        isAlign
        isRow
        key={id}
        onPress={
          headerRenderer
            ? undefined
            : () =>
                sortingSet(
                  isSorted
                    ? sortingF[sortIndex]?.isDescending
                      ? remove(sortingF, sortIndex)
                      : updateArray(sortingF, sortIndex, (v) =>
                          v ? { ...v, isDescending: !v.isDescending } : undefined,
                        )
                    : [{ id }],
                )
        }
        position={SHAPE_POSITION.RELATIVE}
        width={width || TABLE_CELL_WIDTH_DEFAULT}>
        {headerRenderer ? (
          headerRenderer()
        ) : (
          <>
            <Text
              align={align}
              casing={TEXT_CASING.CAPITALIZE}
              isBold
              isEllipsis>
              {label}
            </Text>

            <Appearable
              isActive={isSorted}
              isCenter
              zIndex>
              <Rotatable isActive={!isSorted || sortingF[sortIndex]?.isDescending}>
                <Icon icon="arrowUp" />
              </Rotatable>
            </Appearable>
          </>
        )}
      </Wrapper>
    );
  };

  const renderRow = (
    row: TableRowModel<TType>,
    i: number,
    isFrozenTable: boolean,
  ): ReactElement => (
    <Wrapper
      backgroundColor={
        select && hoveredRowId === row.id
          ? palette(theme.color.palette[THEME_COLOR.PRIMARY][THEME_ROLE.MAIN], {
              alpha: theme.opaque[THEME_SIZE.SMALL],
            })
          : undefined
      }
      border={DIRECTION.TOP}
      borderColor={theme.color.border}
      height={rowHeight ?? theme.shape.size[THEME_SIZE.SMALL]}
      isAlign
      isOverflowHidden
      isRow
      key={row.id}
      onMouseEnter={
        select && elementState !== ELEMENT_STATE.LOADING ? () => hoveredRowIdSet(row.id) : undefined
      }
      onMouseLeave={
        select ? () => hoveredRowIdSet((id) => (id === row.id ? undefined : id)) : undefined
      }
      onPress={
        // frozen cells hold their own controls (checkbox, edit, remove), so they never open the row
        onRowPress && !isFrozenTable && elementState !== ELEMENT_STATE.LOADING
          ? () => onRowPress(row.value)
          : undefined
      }>
      {row.cells.map((cell) => {
        if (cell.isHidden || (cell.isFrozen ?? false) !== (isFrozenTable ?? false)) {
          return null;
        }
        let element: ReactElement | null;
        if (cell.renderer) {
          element = cell.renderer({ id: row.id, index: i, row: row.value, value: cell.value });
        } else if (cell.field) {
          const field = cell.field({ index: i, row: row.value, value: cell.value });
          const onChangeF = field?.props.onChange;
          element = cloneElement(field, {
            error: row.id && cell.columnId && getValue(errors, `${row.id}.${cell.columnId}`),
            onChange: onChange
              ? <TKey extends StringKeyModel<TType>>(value: TType[TKey]) => {
                  const newValue = cloneDeep(data);
                  cell.columnId && newValue && (newValue[i][cell.columnId] = value);
                  onChange(newValue);
                  onChangeF?.(value);
                }
              : onChangeF,
            value: cell.value,
          });
        } else {
          element = (
            <AsyncText
              align={cell.align}
              isEllipsis>
              {isNil(cell.value) ? emptyCell : stringify(cell.value)}
            </AsyncText>
          );
        }
        return (
          <Skeleton
            elementState={elementState}
            key={cell.id}
            width={cell.width || TABLE_CELL_WIDTH_DEFAULT}>
            <Wrapper
              height={rowHeight ?? theme.shape.size[THEME_SIZE.SMALL]}
              justify={FLEX_JUSTIFY.CENTER}>
              {element ?? <AsyncText>{emptyCell}</AsyncText>}
            </Wrapper>
          </Skeleton>
        );
      })}
    </Wrapper>
  );

  const handleScrollSync = (
    position: PositionModel,
    direction: 'x' | 'y',
    target: string,
  ): void => {
    if (isScrolling.current) {
      return;
    }
    isScrolling.current = true;
    const scrollRef = (() => {
      switch (target) {
        case TABLE_COMPONENT_ID_ROWS_LIST:
          return rowsListFrozenRef.current;
        case TABLE_COMPONENT_ID_FROZEN_ROWS_LIST:
          return rowsListRef.current;
        case TABLE_COMPONENT_ID_HEADERS_WRAPPER:
          return rowsWrapperRef.current;
        case TABLE_COMPONENT_ID_ROWS_WRAPPER:
          return headersWrapperRef.current;
        default:
          return undefined;
      }
    })();
    scrollRef?.scrollTo(
      direction === 'x'
        ? { isAnimated: false, x: position.x }
        : { isAnimated: false, y: position.y },
    );
    setTimeout(handleScrollEnd, 16);
  };

  const handleScrollEnd = (): void => {
    isScrolling.current = false;
  };

  const rowHeightF = rowHeight ?? theme.shape.size[THEME_SIZE.SMALL];
  const { thickness } = theme.layout.scrollBar;
  // the horizontal scrollbar gets its own space below the rows, instead of covering the last one
  const rowsHeight = (rowsAreaHeight ?? 0) - thickness;
  const rowsContentHeight = (rows?.length ?? 0) * rowHeightF;

  return rows?.length ? (
    <Wrapper
      {...wrapperProps}
      flex
      isFullWidth={isFullWidth}
      pTop={THEME_SIZE.SMALL}>
      {/* headers */}
      {!isHeadless && (
        <Wrapper
          backgroundColor={isStickyHeaders ? THEME_COLOR_MORE.SURFACE : undefined}
          isAlign
          isRow
          position={isStickyHeaders ? SHAPE_POSITION.STICKY : undefined}
          top={isStickyHeaders ? 0 : undefined}
          zIndex={isStickyHeaders || undefined}>
          {headersFrozen.length > 0 && (
            <Wrapper
              border={DIRECTION.RIGHT}
              isAlign
              isRow
              pHorizontal={THEME_SIZE.SMALL}>
              {headersFrozen.map(renderHeader)}
            </Wrapper>
          )}

          <Wrapper
            flex
            isAlign
            isHorizontalScrollable
            isHorizontalScrollableVisible={false}
            onScroll={(position) =>
              handleScrollSync(position, 'x', TABLE_COMPONENT_ID_HEADERS_WRAPPER)
            }
            onScrollEnd={handleScrollEnd}
            pHorizontal={THEME_SIZE.SMALL}
            ref={headersWrapperRef}>
            {headersUnfrozen.map(renderHeader)}
          </Wrapper>
        </Wrapper>
      )}

      {/* rows */}
      <Wrapper
        flex
        isRow
        onMeasure={({ height }) => rowsAreaHeightSet(height)}
        position={SHAPE_POSITION.RELATIVE}>
        {headersFrozen.length > 0 && (
          <Wrapper
            border={DIRECTION.RIGHT}
            pBottom={thickness}
            pHorizontal={THEME_SIZE.SMALL}>
            <VirtualizedList
              isVerticalScrollable
              isVerticalScrollableVisible={false}
              itemSize={rowHeightF}
              items={rows}
              onScroll={(position) =>
                handleScrollSync(position, 'y', TABLE_COMPONENT_ID_FROZEN_ROWS_LIST)
              }
              ref={rowsListFrozenRef}
              render={(row, i) => renderRow(row, i, true)}
            />
          </Wrapper>
        )}

        <Wrapper
          flex
          isHorizontalScrollable
          onScroll={(position) => handleScrollSync(position, 'x', TABLE_COMPONENT_ID_ROWS_WRAPPER)}
          onScrollEnd={handleScrollEnd}
          pBottom={thickness}
          pHorizontal={THEME_SIZE.SMALL}
          ref={rowsWrapperRef}>
          <VirtualizedList
            isVerticalScrollable
            isVerticalScrollableVisible={false}
            itemSize={rowHeightF}
            items={rows}
            onScroll={(position) => {
              scrollBarRef.current?.setValue(position.y ?? 0);
              handleScrollSync(position, 'y', TABLE_COMPONENT_ID_ROWS_LIST);
            }}
            ref={rowsListRef}
            render={(row, i) => renderRow(row, i, false)}
          />
        </Wrapper>

        {rowsHeight > 0 && rowsContentHeight > rowsHeight + 1 && (
          <TableScrollBar
            contentSize={rowsContentHeight}
            onScrollTo={(position) => rowsListRef.current?.scrollTo(position)}
            ref={scrollBarRef}
            size={rowsHeight}
          />
        )}
      </Wrapper>
    </Wrapper>
  ) : (
    (emptyElement ?? (
      <Wrapper
        flex
        isCenter>
        <Text
          align={FONT_ALIGN.CENTER}
          colorRole={THEME_ROLE.MUTED}>
          {t('core:nothingToShow')}
        </Text>
      </Wrapper>
    ))
  );
};
