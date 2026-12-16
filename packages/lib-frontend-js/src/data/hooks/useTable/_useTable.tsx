import {
  type _UseTableModel,
  type _UseTableParamsModel,
} from '@lib/frontend/data/hooks/useTable/_useTable.models';
import { type TableHeaderModel } from '@lib/frontend/data/hooks/useTable/useTable.models';
import { useTranslation } from '@lib/frontend/locale/hooks/useTranslation/useTranslation';
import { type StringKeyModel } from '@lib/shared/core/core.models';
import {
  columnSizingFeature,
  createSortedRowModel,
  rowSortingFeature,
  sortFn_alphanumeric,
  sortFn_basic,
  sortFn_datetime,
  sortFn_text,
  tableFeatures,
  useTable,
} from '@tanstack/react-table';
import { useMemo } from 'react';

const features = tableFeatures({
  columnSizingFeature,
  rowSortingFeature,
  sortedRowModel: createSortedRowModel(),
  sortFns: {
    alphanumeric: sortFn_alphanumeric,
    basic: sortFn_basic,
    datetime: sortFn_datetime,
    text: sortFn_text,
  },
});

export const _useTable = <TType extends object>({
  columns,
  data,
  idField,
  sorting,
}: _UseTableParamsModel<TType>): _UseTableModel<TType> => {
  const { t } = useTranslation();
  const sortingF = useMemo(
    () => sorting?.map(({ id, isDescending = false }) => ({ desc: isDescending, id })),
    [sorting],
  );
  const table = useTable({
    columns:
      columns?.map(({ id, label, width }) => ({
        accessorKey: id,
        header: label === undefined ? id : t(label),
        minSize: 0,
        size: width ?? 0,
      })) ?? [],
    data: (data ?? []) as Array<TType>,
    features,
    state: sorting ? { sorting: sortingF } : undefined,
  });
  return {
    headers: table.getHeaderGroups().reduce(
      (result, group) => [
        ...result,
        ...group.headers.map((header, i) => {
          const column = columns && columns[i];
          return {
            id: header.id as StringKeyModel<TType>,
            label: header.column.columnDef.header as string,
            width: header.getSize() ?? undefined,
            ...(column
              ? {
                  align: column.align,
                  headerRenderer: column.headerRenderer,
                  isFilterDisabled: column.isFilterDisabled,
                  isFrozen: column.isFrozen,
                  isHidden: column.isHidden,
                }
              : {}),
          };
        }),
      ],
      [] as Array<TableHeaderModel<TType>>,
    ),
    rows:
      table.getRowModel().rows.map((row) => {
        const original = row.original as TType;
        const rowId = `${original[idField] as string}`;
        return {
          cells: row.getAllCells().map((cell, i) => {
            const column = columns && columns[i];
            const value = cell.getValue();
            return {
              id: cell.id as StringKeyModel<TType>,
              value: (column && column.formatter
                ? column.formatter({
                    id: rowId,
                    index: i,
                    row: original,
                    value: value as TType[StringKeyModel<TType>],
                  })
                : (value ?? column?.defaultValue)) as TType[StringKeyModel<TType>],
              width: cell.column.getSize() ?? undefined,
              ...(column
                ? {
                    align: column.align,
                    columnId: column.id,
                    field: column.field,
                    headerRenderer: column.headerRenderer,
                    isFilterDisabled: column.isFilterDisabled,
                    isFrozen: column.isFrozen,
                    isHidden: column.isHidden,
                    label: column.label,
                    renderer: column.renderer,
                  }
                : {}),
            };
          }),
          id: rowId,
          value: original,
        };
      }) ?? [],
  };
};
