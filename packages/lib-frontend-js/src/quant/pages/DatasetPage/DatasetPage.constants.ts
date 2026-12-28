import { type IconPropsModel } from '@lib/frontend/core/components/Icon/Icon.models';
import { THEME_COLOR } from '@lib/frontend/style/style.constants';
import { DATASET_RUN_STATUS } from '@lib/model/quant/Dataset/Dataset.constants';

export const DATASET_DATA_TYPE_ICON: Record<string, IconPropsModel['icon']> = {
  TABLE: 'database',
  TIME_SERIES: 'analytics',
};

export const DATASET_RUN_STATUS_COLOR: Record<DATASET_RUN_STATUS, THEME_COLOR> = {
  [DATASET_RUN_STATUS.FAILURE]: THEME_COLOR.ERROR,
  [DATASET_RUN_STATUS.SUCCESS]: THEME_COLOR.SUCCESS,
};

export const DATASET_RUN_STATUS_ICON: Record<DATASET_RUN_STATUS, IconPropsModel['icon']> = {
  [DATASET_RUN_STATUS.FAILURE]: 'timesCircle',
  [DATASET_RUN_STATUS.SUCCESS]: 'checkCircle',
};
