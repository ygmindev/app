import { Chip } from '@lib/frontend/core/components/Chip/Chip';
import { Text } from '@lib/frontend/core/components/Text/Text';
import { Tile } from '@lib/frontend/core/components/Tile/Tile';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type LFCModel } from '@lib/frontend/core/core.models';
import { DataBoundary } from '@lib/frontend/data/components/DataBoundary/DataBoundary';
import { useTranslation } from '@lib/frontend/locale/hooks/useTranslation/useTranslation';
import { useJobDefinitionResource } from '@lib/frontend/orchestrator/hooks/useJobDefinitionResource/useJobDefinitionResource';
import {
  JOB_DEFINITION_TYPE_ICON,
  JOB_STATUS_COLOR,
  JOB_STATUS_ICON,
} from '@lib/frontend/orchestrator/pages/JobsPage/JobsPage.constants';
import { type JobsPagePropsModel } from '@lib/frontend/orchestrator/pages/JobsPage/JobsPage.models';
import { useLayoutStyles } from '@lib/frontend/style/hooks/useLayoutStyles/useLayoutStyles';
import { THEME_COLOR, THEME_SIZE } from '@lib/frontend/style/style.constants';
import { DateTime } from '@lib/shared/datetime/utils/DateTime/DateTime';
import { DATETIME_FORMAT } from '@lib/shared/datetime/utils/DateTime/DateTime.constants';
import { LOCALE } from '@lib/shared/locale/locale.constants';

export const JobsPage: LFCModel<JobsPagePropsModel> = ({ ...props }) => {
  const { wrapperProps } = useLayoutStyles({ props });
  const { getMany } = useJobDefinitionResource();
  const { t } = useTranslation([LOCALE]);
  return (
    <DataBoundary
      {...wrapperProps}
      id="jobs"
      isVerticalScrollable
      p
      query={getMany}>
      {({ data }) => (
        <Wrapper s>
          {data?.result?.items?.map((v) => (
            <Tile
              icon={v.type ? JOB_DEFINITION_TYPE_ICON[v.type] : undefined}
              key={v._id}
              title={v.name}>
              <Wrapper
                isAlign
                isRow
                s>
                {v.type && (
                  <Chip
                    color={THEME_COLOR.NEUTRAL}
                    icon={JOB_DEFINITION_TYPE_ICON[v.type]}>
                    {v.type}
                  </Chip>
                )}

                {v.lastRunStatus && (
                  <Chip
                    color={JOB_STATUS_COLOR[v.lastRunStatus]}
                    icon={JOB_STATUS_ICON[v.lastRunStatus]}>
                    {v.lastRunStatus}
                  </Chip>
                )}

                {v.lastRunAt && (
                  <Text fontSize={THEME_SIZE.SMALL}>
                    {`${t('core:lastRun')}: ${new DateTime(v.lastRunAt).format(DATETIME_FORMAT.DATE_HOUR_MINUTE)}`}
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
