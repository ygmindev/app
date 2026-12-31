import { sleep } from '@lib/shared/core/utils/sleep/sleep';
import {
  WAIT_FOR_INTERVAL_DEFAULT_MILLISECONDS,
  WAIT_FOR_TIMEOUT_DEFAULT_MILLISECONDS,
} from '@lib/shared/core/utils/waitFor/waitFor.constants';
import { type WaitForParamsModel } from '@lib/shared/core/utils/waitFor/waitFor.models';

export const waitFor = async ({
  condition,
  interval = WAIT_FOR_INTERVAL_DEFAULT_MILLISECONDS,
  timeout = WAIT_FOR_TIMEOUT_DEFAULT_MILLISECONDS,
}: WaitForParamsModel): Promise<boolean> => {
  const end = Date.now() + timeout;
  while (!(await condition())) {
    if (Date.now() >= end) return false;
    await sleep(interval);
  }
  return true;
};
