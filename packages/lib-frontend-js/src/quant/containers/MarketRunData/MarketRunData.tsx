import { Chip } from '@lib/frontend/core/components/Chip/Chip';
import { Text } from '@lib/frontend/core/components/Text/Text';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { Table } from '@lib/frontend/data/components/Table/Table';
import { type TableColumnModel } from '@lib/frontend/data/hooks/useTable/useTable.models';
import { useTranslation } from '@lib/frontend/locale/hooks/useTranslation/useTranslation';
import { MARKET_RUN_DATA_LIMIT } from '@lib/frontend/quant/containers/MarketRunData/MarketRunData.constants';
import { type MarketRunDataPropsModel } from '@lib/frontend/quant/containers/MarketRunData/MarketRunData.models';
import { useMarketDataPointResource } from '@lib/frontend/quant/hooks/useMarketDataPointResource/useMarketDataPointResource';
import { QUANT } from '@lib/frontend/quant/quant.constants';
import { formatCreated } from '@lib/frontend/quant/resources/MarketCollectionRun/MarketCollectionRun.constants';
import { compareRecordKeys } from '@lib/frontend/quant/utils/compareRecordKeys/compareRecordKeys';
import { formatAsOfDate } from '@lib/frontend/quant/utils/formatAsOfDate/formatAsOfDate';
import { formatMarketValue } from '@lib/frontend/quant/utils/formatMarketValue/formatMarketValue';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { useTheme } from '@lib/frontend/style/hooks/useTheme/useTheme';
import { THEME_COLOR, THEME_SIZE } from '@lib/frontend/style/style.constants';
import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { type PartialModel, type StringKeyModel } from '@lib/shared/core/core.models';
import sumBy from 'lodash/sumBy';

type PointModel = PartialModel<MarketDataPointModel>;

export const MarketRunData: LFCModel<MarketRunDataPropsModel> = ({ run, ...props }) => {
  const { t } = useTranslation([QUANT]);
  const theme = useTheme();
  const { wrapperProps } = useLayoutStyles({ props });
  const { getMany } = useMarketDataPointResource();

  const sources = run.sources ?? [];
  const nExpected = sumBy(sources, (v) => v.n_records ?? 0);

  // `Text` rather than the default cell, which would read 'fred://...' as a translation key
  const getColumn = (
    id: StringKeyModel<PointModel>,
    width: number,
    getText: (row: PointModel) => string | undefined,
  ): TableColumnModel<PointModel> => ({
    id,
    label: t(`quant:${id}`),
    renderer: ({ row }) => <Text isEllipsis>{(row && getText(row)) || '-'}</Text>,
    width,
  });

  const columns: Array<TableColumnModel<PointModel>> = [
    getColumn('source', 190, (v) => v.source),
    getColumn('record_key', 120, (v) => v.record_key),
    getColumn('field_name', 120, (v) => v.field_name),
    getColumn('value', 110, formatMarketValue),
    getColumn('raw_value', 180, (v) => v.raw_value),
    getColumn('as_of_date', 130, (v) => formatAsOfDate(v.as_of_date)),
    getColumn('source_url', 520, (v) => v.source_url),
  ];

  return (
    <Wrapper
      {...wrapperProps}
      flex
      p
      s>
      <Wrapper s={THEME_SIZE.SMALL}>
        <Text color={THEME_COLOR.NEUTRAL}>
          {t('quant:collectedAt', { value: formatCreated(run.created) })}
        </Text>

        <Wrapper
          isAlign
          isRow
          isWrap
          s={THEME_SIZE.SMALL}>
          {sources.map(({ error, n_records, source }) => (
            <Chip
              color={
                error ? THEME_COLOR.ERROR : n_records ? THEME_COLOR.SUCCESS : THEME_COLOR.NEUTRAL
              }
              key={source}>
              {() => `${source} (${n_records ?? 0})`}
            </Chip>
          ))}
        </Wrapper>

        {sources.map(
          ({ error, source }) =>
            error && (
              <Text
                color={THEME_COLOR.ERROR}
                fontSize={THEME_SIZE.SMALL}
                key={source}>
                {`${source}: ${error}`}
              </Text>
            ),
        )}
      </Wrapper>

      <DataBoundary
        flex
        id={`${QUANT}.marketRunData.${run._id}`}
        query={async () =>
          run._id
            ? (
                await getMany({
                  filter: [{ field: 'run_id', value: run._id }],
                  options: { limit: MARKET_RUN_DATA_LIMIT },
                })
              ).result
            : undefined
        }>
        {({ data }) => {
          const points = [...(data?.items ?? [])].sort(
            (a, b) =>
              (a.source ?? '').localeCompare(b.source ?? '') ||
              compareRecordKeys(a.record_key ?? '', b.record_key ?? '') ||
              new Date(b.as_of_date ?? 0).getTime() - new Date(a.as_of_date ?? 0).getTime(),
          );
          const tableHeight =
            points.length * theme.shape.size[THEME_SIZE.SMALL] +
            theme.shape.size[THEME_SIZE.MEDIUM] +
            theme.shape.spacing[THEME_SIZE.LARGE];
          return (
            <Wrapper s>
              {points.length < nExpected && (
                <Text color={THEME_COLOR.WARNING}>
                  {points.length === MARKET_RUN_DATA_LIMIT
                    ? t('quant:limitedMessage', { total: nExpected, value: points.length })
                    : t('quant:replacedMessage', { total: nExpected, value: points.length })}
                </Text>
              )}

              {points.length > 0 ? (
                <Wrapper height={tableHeight}>
                  <Table<PointModel>
                    columns={columns}
                    data={points}
                    idField="_id"
                  />
                </Wrapper>
              ) : nExpected ? null : (
                <Text color={THEME_COLOR.NEUTRAL}>{t('quant:emptyMessage')}</Text>
              )}
            </Wrapper>
          );
        }}
      </DataBoundary>
    </Wrapper>
  );
};
