import { Environment } from '@lib/backend/environment/utils/Environment/Environment';
import { fromConfig } from '@lib/backend/file/utils/fromConfig/fromConfig';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { fromWorking } from '@lib/backend/file/utils/fromWorking/fromWorking';
import { joinPaths } from '@lib/backend/file/utils/joinPaths/joinPaths';
import { BUILD_DIR } from '@lib/config/file/file.constants';
import { type _TestConfigModel, type TestConfigModel } from '@lib/config/node/test/test.models';
import { _typescript } from '@lib/config/node/typescript/_typescript';
import { BOOLEAN_STRING } from '@lib/shared/core/core.constants';
import { cartesianString } from '@lib/shared/core/utils/cartesianString/cartesianString';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PLATFORM } from '@lib/shared/platform/platform.constants';
import mapValues from 'lodash/mapValues';
import omit from 'lodash/omit';
import reduce from 'lodash/reduce';
import trim from 'lodash/trim';
import trimStart from 'lodash/trimStart';
import { join } from 'path';
import { pathsToModuleNameMapper } from 'ts-jest';

// React Native and Expo packages are published untranspiled
const REACT_NATIVE_MODULES = '(@[^/]+/)?(react-native|expo)[^/]*|@expo/[^/]+';

export const _test = ({
  bundle,
  cacheDir,
  eteExtension,
  fileExtensions,
  isWatch,
  match,
  mockPath,
  outDir,
  root,
  specExtension,
  timeout,
  typescript,
}: TestConfigModel): _TestConfigModel => {
  const environment = Container.get(Environment);
  const { aliases, dedupe, define, extensions, transpileModules } = bundle;
  const isWeb = environment.variables.ENV_PLATFORM === PLATFORM.WEB;
  const { compilerOptions } = _typescript(typescript);

  const testExtension =
    environment.variables.TEST_IS_ETE === BOOLEAN_STRING.TRUE ? eteExtension : specExtension;
  const testPrefix = root && root !== fromRoot() ? '<rootDir>' : '<rootDir>/packages/*';

  return {
    cacheDirectory: fromWorking(BUILD_DIR, cacheDir, outDir),

    collectCoverage: true,

    coverageDirectory: fromWorking(BUILD_DIR, outDir, 'coverage'),

    coverageReporters: ['lcov'],

    detectOpenHandles: !isWeb,

    forceExit: true,

    // `define` values are source text for the bundler, whereas Jest assigns them as they are
    globals: mapValues(omit(define, 'global'), (v) =>
      v === 'true' || v === 'false' ? v === 'true' : v,
    ),

    maxWorkers: isWeb ? '50%' : 1,

    moduleFileExtensions: extensions.map((ext) => trimStart(ext, '.')),

    moduleNameMapper: {
      ...reduce(
        aliases,
        (result, { from, to }) => ({
          ...result,
          ...(from instanceof RegExp ? { [from.source]: to } : { [`^${from}$`]: to }),
        }),
        {},
      ),
      ...reduce(
        dedupe,
        (result, name) => ({
          ...result,
          [`^${name}(/.*)?$`]: `${fromRoot('node_modules', name)}$1`,
        }),
        {},
      ),
      ...(compilerOptions?.paths
        ? pathsToModuleNameMapper(compilerOptions.paths, { prefix: `${fromRoot()}/` })
        : {}),
      [`(${fileExtensions.join('|')})$`]: join(mockPath, 'file'),
    },

    preset: 'ts-jest',

    reporters: [
      'default',
      [
        'jest-html-reporters',
        {
          darkTheme: true,
          openReport: false,
          publicPath: fromWorking(BUILD_DIR, outDir, 'reports'),
        },
      ],
    ],

    resolver: fromConfig('node/test/_resolver.js'),

    rootDir: root ?? fromRoot(),

    roots: ['<rootDir>', fromRoot(), fromConfig('node/test')],

    setupFilesAfterEnv: [fromConfig('node/test/_initialize.ts')],

    testEnvironment: isWeb ? fromConfig('node/test/_environment.ts') : 'node',

    testMatch: testExtension
      ? reduce(
          cartesianString([testExtension], extensions),
          (result, ext) => {
            const extF = trim(ext, '.');
            return [
              ...result,
              joinPaths([`${testPrefix}/tests/**/${match || '*'}*`], { extension: extF }),
              joinPaths([`${testPrefix}/tests/**/_${match || '*'}*`], { extension: extF }),
            ];
          },
          [] as Array<string>,
        )
      : [],

    testTimeout: timeout,

    transform: {
      '^.+\\.(t|j)sx?$': [
        'ts-jest',
        { diagnostics: false, tsconfig: { ...compilerOptions, isolatedModules: true } },
      ],
    },

    // Skips the outer `node_modules/.pnpm/` so that only the actual package name is matched
    transformIgnorePatterns: transpileModules?.length
      ? [
          `/node_modules/(?!\\.pnpm/)(?!(${[...transpileModules, REACT_NATIVE_MODULES].join('|')})/)`,
        ]
      : ['/node_modules/'],

    watch: isWatch,

    workerIdleMemoryLimit: '2GB',
  };
};
