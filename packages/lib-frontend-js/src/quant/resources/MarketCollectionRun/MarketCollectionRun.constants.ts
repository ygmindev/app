import { TIMEZONE_DEFAULT } from '@lib/config/locale/internationalize/internationalize.constants';
import { type ResourceParamsModel } from '@lib/frontend/resource/resource.models';
import { MARKET_COLLECTION_RUN_RESOURCE_NAME } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.constants';
import { type MarketCollectionRunModel } from '@lib/model/quant/MarketCollectionRun/MarketCollectionRun.models';
import { type MarketRunSourceModel } from '@lib/model/quant/MarketRunSource/MarketRunSource.models';
import { DATA_TYPE } from '@lib/shared/data/data.constants';
import { DateTime } from '@lib/shared/datetime/utils/DateTime/DateTime';
import { DATETIME_FORMAT } from '@lib/shared/datetime/utils/DateTime/DateTime.constants';

// `ResourceTable` passes placeholder text instead of a date while loading
const formatCreated = (value?: Date | string): string =>
  value && !Number.isNaN(new Date(value).getTime())
    ? new DateTime(new Date(value)).format(DATETIME_FORMAT.DATE_HOUR_MINUTE, {
        tz: TIMEZONE_DEFAULT,
      })
    : String(value ?? '');

const formatSource = ({
  error,
  n_observations,
  n_records,
  source,
}: MarketRunSourceModel): string =>
  error
    ? `${source} (error: ${error})`
    : `${source} (${n_records ?? 0} rec / ${n_observations ?? 0} obs)`;

export const MARKET_COLLECTION_RUN_RESOURCE_PARAMS = {
  fields: [
    {
      formatter: ({ value }) => formatCreated(value as Date | string | undefined),
      id: 'created',
      type: DATA_TYPE.DATE_TIME,
      width: 200,
    },
    { id: 'domain' },
    {
      fields: [{ id: 'source' }, { id: 'n_records' }, { id: 'n_observations' }, { id: 'error' }],
      // `ResourceTable` passes placeholder text instead of an array while loading
      formatter: ({ value }) =>
        Array.isArray(value)
          ? (value as Array<MarketRunSourceModel>).map(formatSource).join(', ')
          : ((value as string | undefined) ?? ''),
      id: 'sources',
      isFilterDisabled: true,
      width: 600,
    },
  ],
  name: MARKET_COLLECTION_RUN_RESOURCE_NAME,
} satisfies ResourceParamsModel<MarketCollectionRunModel>;
