import { type TestConfigModel } from '@lib/config/node/test/test.models';

export type TestParamsModel = Pick<TestConfigModel, 'isWatch' | 'match'> & {
  files?: string;
};

export type TestModel = Record<string, never>;
