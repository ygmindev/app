import { children } from '@lib/backend/file/utils/children/children';
import { moveFile } from '@lib/backend/file/utils/moveFile/moveFile';
import { generateConfig } from '@lib/config/generate/generate';
import { testConfig } from '@lib/config/node/test/test.base';
import { merge } from '@lib/shared/core/utils/merge/merge';
import { buildTask } from '@tool/task/core/utils/buildTask/buildTask';
import { GENERATE } from '@tool/task/generate/tasks/generate/generate.constants';
import {
  type GenerateModel,
  type GenerateParamsModel,
} from '@tool/task/generate/tasks/generate/generate.models';
import { boilerplate } from '@tool/task/generate/utils/boilerplate/boilerplate';

const { templateDir } = generateConfig.params();

const toTemplateVariables = (raw: Record<string, unknown>): Record<string, string> => {
  const result: Record<string, string> = {};
  for (const [key, value] of Object.entries(raw)) {
    if (key === '_' || key === 'template' || value === undefined || value === null) {
      continue;
    }
    const token =
      key.startsWith('{{') && key.endsWith('}}')
        ? key
        : `{{${key.replaceAll('-', '_').toUpperCase()}}}`;
    result[token] = String(value);
  }
  return result;
};

export const generate = buildTask<GenerateParamsModel, GenerateModel>({
  description:
    'Scaffold compliant modules from packages/tool-task-js/templates (--template=<name> --<VAR>=<value>).',

  name: GENERATE,

  prompts: [
    {
      key: 'template',
      options: children(templateDir, { isDirectory: true }).map(({ name }) => ({ id: name })),
    },
  ],

  task: async ({ template, ...rest }) => {
    if (template) {
      const { generator, templateDir } = generateConfig.params();
      const { onSuccess, outPathname, prepare } = generator?.[template] || {};
      const cliVariables = toTemplateVariables(rest);
      const params = merge([
        { onSuccess, outPathname, variables: cliVariables },
        prepare ? await prepare() : {},
      ]);
      const files = await boilerplate({ ...params, template, templateDir });
      const { eteExtension, specExtension } = testConfig.params();
      const testFiles = files.filter(
        (v) => v.includes(eteExtension) || v.includes(specExtension) || v.includes('_test'),
      );
      for (const file of testFiles) {
        void moveFile({ from: file, to: file.replace('/src/', '/tests/') });
      }
      return {};
    }
    return {};
  },
});
