import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { writeFile } from '@lib/backend/file/utils/writeFile/writeFile';
import { type GeneratorParamsModel } from '@lib/config/generate/generate.models';
import { packageInfo } from '@lib/shared/core/utils/packageInfo/packageInfo';
import { sort } from '@lib/shared/core/utils/sort/sort';
import { stringify } from '@lib/shared/core/utils/stringify/stringify';
import { prompt } from '@tool/task/core/utils/prompt/prompt';
import { existsSync, readFileSync } from 'fs';
import uniq from 'lodash/uniq';

export const jsPackage: GeneratorParamsModel = {
  onSuccess: async ({ variables }) => {
    const root = variables?.['{{ROOT}}'];
    const target = variables?.['{{TARGET}}'];

    if (root && target) {
      const pathname = fromRoot('package.json');
      const value = packageInfo(fromRoot());
      value.bundledDependencies = [...(value.bundledDependencies ?? []), target];
      value.bundledDependencies = sort(uniq(value.bundledDependencies));
      writeFile({ pathname, value: stringify(value) });

      const tsconfigPathname = fromRoot('tsconfig.json');
      if (existsSync(tsconfigPathname)) {
        const tsconfig = JSON.parse(readFileSync(tsconfigPathname, 'utf8')) as {
          compilerOptions?: { paths?: Record<string, Array<string>> };
        };
        if (tsconfig.compilerOptions?.paths) {
          const nextPaths: Record<string, Array<string>> = {
            ...tsconfig.compilerOptions.paths,
            [`${target}/*`]: [`./packages/${root}/src/*`],
          };
          tsconfig.compilerOptions.paths = Object.fromEntries(
            Object.entries(nextPaths).sort(([a], [b]) => a.localeCompare(b)),
          );
          writeFile({ pathname: tsconfigPathname, value: stringify(tsconfig) });
        }
      }
    }
  },

  prepare: async () => {
    const { name } = await prompt<{ name: string }>([{ key: 'name' }]);
    return { output: fromPackages(), variables: { '{{NAME}}': name, '{{ROOT}}': name } };
  },
};
