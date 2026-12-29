import { fromGlobs } from '@lib/backend/file/utils/fromGlobs/fromGlobs';
import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { bundleConfig as configBase } from '@lib/config/node/bundle/bundle.base';
import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { PLATFORM } from '@lib/shared/platform/platform.constants';

export const bundleConfig = configBase.extend(() => ({
  aliases: filterNil([
    process.env.NODE_ENV !== 'production' && { from: /^graphql$/, to: 'graphql/index.js' },
    process.env.NODE_ENV !== 'production' && {
      from: /^graphql-type-json$/,
      to: 'graphql-type-json/lib/index.js',
    },
  ]),

  envPrefix: ['SERVER_'],

  externals: [/node_modules/, '@eslint/js', 'globals', 'canvas'],

  platform: PLATFORM.NODE,

  preBundle: [
    ...fromGlobs([fromPackages('*/src/**/*.transport.ts')], { isAbsolute: true }).map((v) => ({
      entryFiles: v,
    })),
  ],

  transpilePatterns: [],
}));
