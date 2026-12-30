import { fromWorking } from '@lib/backend/file/utils/fromWorking/fromWorking';
import { DIST_DIR } from '@lib/config/file/file.constants';
import { type _BundleConfigModel } from '@lib/config/node/bundle/bundle.models';
import { bundleConfig } from '@lib/config/node/bundle/bundle.node';
import { merge } from '@lib/shared/core/utils/merge/merge';
import { MERGE_STRATEGY } from '@lib/shared/core/utils/merge/merge.constants';
import {
  type _NodeBuildModel,
  type _NodeBuildParamsModel,
} from '@tool/task/node/tasks/nodeBuild/_nodeBuild.models';
import { build, type InlineConfig } from 'vite';

export const _nodeBuild = async ({
  configRaw,
  entryFiles,
  format,
  isBundleDependencies,
  outDirname,
  watch,
}: _NodeBuildParamsModel): Promise<_NodeBuildModel> => {
  let config: _BundleConfigModel | undefined = configRaw ?? {};
  config = merge(
    [
      bundleConfig.config(
        {
          entryFiles,
          format,
          isBundleDependencies,
          outDirname: outDirname ?? fromWorking(DIST_DIR),
          watch,
        },
        MERGE_STRATEGY.DEEP_PREPEND,
      ),
      config,
    ],
    MERGE_STRATEGY.DEEP_PREPEND,
  );
  // builds once: the process ends with the task, so a watcher would stop before writing anything
  await build({
    ...config,
    build: { ...config?.build, watch: null },
    configFile: false,
  } as InlineConfig);
};
