import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { fromWorking } from '@lib/backend/file/utils/fromWorking/fromWorking';
import { type PackageManagerConfigModel } from '@lib/config/python/packageManager/packageManager.models';
import { Config } from '@lib/config/utils/Config/Config';

export const packageManagerConfig = new Config<PackageManagerConfigModel>({
  params: () => ({
    // TODO: ignore fixed versions
    fixedVersions: {},

    installCommand: (names, packages, options = {}) => {
      const pwd = fromWorking();
      const command = packages
        ? packages
            .map(
              (v) =>
                `cd ${fromPackages(v)} && ${
                  names ? `uv add ${options.isDev ? '--dev ' : ''}${names}` : 'uv sync'
                }`,
            )
            .join(' && ')
        : 'uv sync';
      return `${command} && cd ${pwd}`;
    },

    name: 'uv',

    pythonVersionCommand: (version, packages) => {
      const pwd = fromWorking();
      const command = packages
        ? packages
            .map((v) => `cd ${fromPackages(v)} && uv python pin ${version} && uv sync`)
            .join(' && ')
        : `uv python pin ${version} && uv sync`;
      return `${command} && cd ${pwd}`;
    },

    removeCommand: (names, packages) => {
      const pwd = fromWorking();
      const command = packages
        ? packages.map((v) => `cd ${fromPackages(v)} && uv remove ${names}`).join(' && ')
        : '';
      return `${command} && cd ${pwd}`;
    },
  }),
});

export const packageManagerCofing = packageManagerConfig;
