import { fromGlobs } from '@lib/backend/file/utils/fromGlobs/fromGlobs';
import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { bundleConfig as configBase } from '@lib/config/node/bundle/bundle.base';
import { taskConfig } from '@lib/config/task/task';
import { filterNil } from '@lib/shared/core/utils/filterNil/filterNil';
import { PLATFORM } from '@lib/shared/platform/platform.constants';

export const bundleConfig = configBase.extend(() => {
  const { taskExtension, tasksPathname, workflowExtension, workflowsPathname } =
    taskConfig.params();

  return {
    aliases: filterNil([
      process.env.NODE_ENV !== 'production' && { from: /^graphql$/, to: 'graphql/index.js' },
      process.env.NODE_ENV !== 'production' && {
        from: /^graphql-type-json$/,
        to: 'graphql-type-json/lib/index.js',
      },
    ]),

    barrelFiles: [
      [
        fromGlobs([fromPackages(`*/src/**/*/*${taskExtension}`)], { isAbsolute: true }),
        { outPathname: tasksPathname },
      ],

      [
        fromGlobs([fromPackages(`*/src/**/*/*${workflowExtension}`)], { isAbsolute: true }),
        { outPathname: workflowsPathname },
      ],
    ],

    envPrefix: ['SERVER_'],

    externals: [/node_modules/, '@eslint/js', 'globals', 'canvas'],

    platform: PLATFORM.NODE,

    preBundle: [
      ...fromGlobs([fromPackages('*/src/**/*.transport.ts')], { isAbsolute: true }).map((v) => ({
        entryFiles: v,
      })),
    ],

    transpilePatterns: [],
  };
});
