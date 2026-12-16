import { initialize as initializeBackend } from '@lib/backend/setup/utils/initialize/initialize';
import {
  type InitializeModel,
  type InitializeParamsModel,
} from '@service/lambda/setup/utils/initialize/initialize.models';

let isInitialized = false;

export const initialize = async ({
  ...params
}: InitializeParamsModel): Promise<InitializeModel> => {
  if (!isInitialized) {
    isInitialized = true;
    await initializeBackend({ ...params });
  }
};
