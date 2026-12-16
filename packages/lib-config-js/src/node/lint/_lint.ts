import eslintPlugin from '@eslint/js';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { type _LintConfigModel, type LintConfigModel } from '@lib/config/node/lint/lint.models';
import { trimValue } from '@lib/shared/core/utils/trimValue/trimValue';
import { flatConfigs as importPlugin } from 'eslint-plugin-import';
import jsoncPlugin from 'eslint-plugin-jsonc';
import perfectionist from 'eslint-plugin-perfectionist';
import prettierPlugin from 'eslint-plugin-prettier/recommended';
import reactPlugin from 'eslint-plugin-react';
import unusedImportsPlugin from 'eslint-plugin-unused-imports';
import { defineConfig } from 'eslint/config';
import globals from 'globals';
import tseslint from 'typescript-eslint';

const CODE_FILES = ['**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}'];

export const _lint = ({
  exclude,
  indentWidth,
  isParenthesis,
  isSameLine,
  isSingleQuote,
  isSpacing,
  isTrailingComma,
  printWidth,
  unusedIgnore,
}: LintConfigModel): _LintConfigModel => {
  const rootDir = fromRoot();

  return defineConfig(
    {
      ignores: exclude,
    },

    ...jsoncPlugin.configs['flat/recommended-with-jsonc'],

    {
      extends: [
        eslintPlugin.configs.recommended,
        ...tseslint.configs.recommended,
        reactPlugin.configs.flat.recommended,
        reactPlugin.configs.flat['jsx-runtime'],
        importPlugin.recommended,
      ],
      files: CODE_FILES,
      languageOptions: {
        ecmaVersion: 'latest',
        globals: trimValue({
          ...globals.browser,
          ...globals.jest,
          ...globals.node,
          ...globals.serviceworker,
        }),
        parser: tseslint.parser,
        parserOptions: {
          allowDefaultProject: true,
          projectService: true,
          tsconfigRootDir: rootDir,
        },
        sourceType: 'module',
      },
      plugins: {
        perfectionist,
        'unused-imports': unusedImportsPlugin,
      },
      rules: {
        '@typescript-eslint/consistent-type-definitions': ['error', 'type'],
        '@typescript-eslint/consistent-type-imports': [
          'error',
          { fixStyle: 'inline-type-imports', prefer: 'type-imports' },
        ],
        '@typescript-eslint/explicit-function-return-type': ['warn', { allowExpressions: true }],
        '@typescript-eslint/member-ordering': [
          'error',
          {
            default: {
              memberTypes: ['field', 'constructor', 'method'],
              order: 'alphabetically',
            },
          },
        ],
        '@typescript-eslint/no-empty-interface': 'off',
        '@typescript-eslint/no-floating-promises': ['error', { ignoreVoid: true }],
        '@typescript-eslint/no-require-imports': ['error', { allow: ['/*\\.js$'] }],
        '@typescript-eslint/no-unnecessary-type-constraint': 'off',
        '@typescript-eslint/no-unused-expressions': [
          'warn',
          { allowShortCircuit: true, allowTaggedTemplates: true, allowTernary: true },
        ],
        '@typescript-eslint/no-unused-vars': 'off',
        '@typescript-eslint/no-var-requires': 'off',
        '@typescript-eslint/require-await': 'off',
        '@typescript-eslint/restrict-template-expressions': [
          'error',
          { allowBoolean: true, allowNullish: true },
        ],
        '@typescript-eslint/return-await': ['error', 'in-try-catch'],
        '@typescript-eslint/unbound-method': 'off',
        'no-empty': ['warn', { allowEmptyCatch: true }],
        'no-param-reassign': 'error',
        'no-return-await': 'off',
        'no-unused-expressions': 'off',
        'no-unused-vars': 'off',
        'object-shorthand': 'error',
        'perfectionist/sort-enums': ['error', { ignoreCase: false, type: 'alphabetical' }],
        'perfectionist/sort-imports': [
          'error',
          { ignoreCase: false, newlinesBetween: 1, type: 'alphabetical' },
        ],
        'perfectionist/sort-objects': ['error', { ignoreCase: false, type: 'alphabetical' }],
        'prefer-destructuring': 'error',
        quotes: ['error', isSingleQuote ? 'single' : 'double', { avoidEscape: true }],
        'react/display-name': 'off',
        'react/jsx-key': 'off',
        'react/jsx-newline': 'error',
        'react/jsx-sort-props': 'error',
        'react/no-unknown-property': ['warn', { ignore: ['css'] }],
        'react/prop-types': 'off',
        'unused-imports/no-unused-imports': 'error',
        'unused-imports/no-unused-vars': [
          'warn',
          {
            args: 'after-used',
            argsIgnorePattern: unusedIgnore,
            vars: 'all',
            varsIgnorePattern: unusedIgnore,
          },
        ],
      },
      settings: {
        'import/resolver': {
          typescript: {
            alwaysTryTypes: true,
            project: fromRoot('tsconfig.json'),
          },
        },
        react: {
          version: '19',
        },
      },
    },

    prettierPlugin,
    {
      rules: {
        'prettier/prettier': [
          'error',
          {
            arrowParens: isParenthesis ? 'always' : 'never',
            bracketSameLine: isSameLine,
            bracketSpacing: isSpacing,
            printWidth,
            singleAttributePerLine: isSameLine,
            singleQuote: isSingleQuote,
            tabWidth: indentWidth,
            trailingComma: isTrailingComma ? 'all' : 'none',
          },
        ],
      },
    },
  ) as _LintConfigModel;
};
