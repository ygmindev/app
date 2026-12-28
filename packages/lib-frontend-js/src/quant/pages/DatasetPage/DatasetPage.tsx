import { TIMEZONE_DEFAULT } from '@lib/config/locale/internationalize/internationalize.constants';
import { Chip } from '@lib/frontend/core/components/Chip/Chip';
import { Text } from '@lib/frontend/core/components/Text/Text';
import { Tile } from '@lib/frontend/core/components/Tile/Tile';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { useTranslation } from '@lib/frontend/locale/hooks/useTranslation/useTranslation';
import { useDatasetResource } from '@lib/frontend/quant/hooks/useDatasetResource/useDatasetResource';
import {
  DATASET_DATA_TYPE_ICON,
  DATASET_RUN_STATUS_COLOR,
  DATASET_RUN_STATUS_ICON,
} from '@lib/frontend/quant/pages/DatasetPage/DatasetPage.constants';
import { type DatasetPagePropsModel } from '@lib/frontend/quant/pages/DatasetPage/DatasetPage.models';
import { DATASET } from '@lib/frontend/quant/quant.constants';
import { useRouter } from '@lib/frontend/route/hooks/useRouter/useRouter';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { THEME_COLOR, THEME_SIZE } from '@lib/frontend/style/style.constants';
import { LOCALE } from '@lib/shared/locale/locale.constants';

export const DatasetPage: LFCModel<DatasetPagePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const { getMany } = useDatasetResource();
  const { push } = useRouter();
  const { t } = useTranslation([LOCALE]);
  return (
    <DataBoundary
      {...wrapperProps}
      id="datasets"
      isVerticalScrollable
      p
      query={getMany}>
      {({ data }) => (
        <Wrapper s>
          {data?.result?.items?.map((v) => (
            <Tile
              description={v.description}
              icon={v.data_type ? DATASET_DATA_TYPE_ICON[v.data_type] : undefined}
              key={v._id}
              onPress={() =>
                v._id && push({ params: { id: v._id, title: v.name }, pathname: DATASET })
              }
              title={v.name}>
              <Wrapper
                isAlign
                isRow
                s>
                <Chip
                  color={THEME_COLOR.NEUTRAL}
                  icon="repeat">
                  {v.frequency}
                </Chip>

                {v.last_run_status && (
                  <Chip
                    color={DATASET_RUN_STATUS_COLOR[v.last_run_status]}
                    icon={DATASET_RUN_STATUS_ICON[v.last_run_status]}>
                    {v.last_run_status}
                  </Chip>
                )}

                {v.last_run_at && (
                  <Text fontSize={THEME_SIZE.SMALL}>
                    {`${t('locale:lastRun')}: ${new Intl.DateTimeFormat('en-US', {
                      day: 'numeric',
                      hour: 'numeric',
                      minute: '2-digit',
                      month: 'short',
                      timeZone: TIMEZONE_DEFAULT,
                      year: 'numeric',
                    }).format(new Date(v.last_run_at))}`}
                  </Text>
                )}
              </Wrapper>
            </Tile>
          ))}
        </Wrapper>
      )}
    </DataBoundary>
  );
};
