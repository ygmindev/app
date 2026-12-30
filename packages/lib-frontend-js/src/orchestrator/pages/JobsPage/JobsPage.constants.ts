import { type IconPropsModel } from '@lib/frontend/core/components/Icon/Icon.models';
import { THEME_COLOR } from '@lib/frontend/style/style.constants';
import { JOB_STATUS, JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';

export const JOB_STATUS_COLOR: Record<JOB_STATUS, THEME_COLOR> = {
  [JOB_STATUS.CANCELLED]: THEME_COLOR.NEUTRAL,
  [JOB_STATUS.FAIL]: THEME_COLOR.ERROR,
  [JOB_STATUS.RUNNING]: THEME_COLOR.PRIMARY,
  [JOB_STATUS.STARTED]: THEME_COLOR.PRIMARY,
  [JOB_STATUS.SUCCESS]: THEME_COLOR.SUCCESS,
  [JOB_STATUS.UNKNOWN]: THEME_COLOR.NEUTRAL,
};

export const JOB_STATUS_ICON: Record<JOB_STATUS, IconPropsModel['icon']> = {
  [JOB_STATUS.CANCELLED]: 'stop',
  [JOB_STATUS.FAIL]: 'timesCircle',
  [JOB_STATUS.RUNNING]: 'play',
  [JOB_STATUS.STARTED]: 'play',
  [JOB_STATUS.SUCCESS]: 'checkCircle',
  [JOB_STATUS.UNKNOWN]: 'ban',
};

export const JOB_TYPE_ICON: Record<JOB_TYPE, IconPropsModel['icon']> = {
  [JOB_TYPE.PIPELINE]: 'play',
  [JOB_TYPE.TASK]: 'filter',
  [JOB_TYPE.WORKFLOW]: 'repeat',
};
