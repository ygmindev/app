import { fileInfo } from '@lib/backend/file/utils/fileInfo/fileInfo';
import { fromGlobs } from '@lib/backend/file/utils/fromGlobs/fromGlobs';
import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { joinPaths } from '@lib/backend/file/utils/joinPaths/joinPaths';
import { type TaskModel } from '@lib/backend/orchestrator/orchestrator.models';
import { taskConfig } from '@lib/config/task/task';
import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type PromptArrayModel } from '@lib/model/orchestrator/Prompt/Prompt.models';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
import { Bootstrappable } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable';
import { packageInfo } from '@lib/shared/core/utils/packageInfo/packageInfo';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { type CliModel, type CliRegistryModel } from '@tool/task/core/utils/Cli/Cli.models';
import { parseArgs } from '@tool/task/core/utils/parseArgs/parseArgs';
import { prompt } from '@tool/task/core/utils/prompt/prompt';
import kebabCase from 'lodash/kebabCase';
import toNumber from 'lodash/toNumber';

type CliMetaArgsModel = ExecutionContextModel & {
  h?: boolean;
  help?: boolean;
  json?: boolean;
  list?: boolean;
  'no-interactive'?: boolean;
  noInteractive?: boolean;
  workers?: number | string;
  yes?: boolean;
};

export class Cli extends Bootstrappable implements CliModel {
  protected _aliases: Record<string, string> = {};

  protected _explicitAliases = new Set<string>();

  protected _registry: Record<string, CliRegistryModel>;

  constructor() {
    super();
    this._registry = {};
  }

  get aliases(): Record<string, string> {
    return this._aliases;
  }

  get registry(): Record<string, CliRegistryModel> {
    return this._registry;
  }

  getAliasFor = (name: string): string | undefined =>
    Object.entries(this._aliases).find(([, target]) => target === name)?.[0];

  onInitialize = async (): Promise<void> => {
    const { taskExtension } = taskConfig.params();

    const taskPathnames = fromGlobs([joinPaths(['src/**/*'], { extension: taskExtension })], {
      isAbsolute: true,
      root: fromPackages('tool-task-js'),
    });

    for (const v of taskPathnames) {
      const { main } = fileInfo(v);
      const func = (await import(v))[main] as TaskModel & {
        alias?: string;
        description?: string;
        prompts?: PromptArrayModel<unknown>;
      };
      this.register(main, {
        alias: func?.alias,
        description: func?.description,
        func,
        pathname: v,
        prompts: func?.prompts,
      });
    }
  };

  printList = (asJson: boolean): void => {
    const entries = Object.entries(this._registry)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([entryName, meta]) => ({
        alias: this.getAliasFor(entryName),
        description: meta.description,
        name: entryName,
        prompts: (meta.prompts ?? []).map((p) => ({
          isOptional: Boolean(p.isOptional),
          key: p.key,
          type: p.type,
        })),
      }));

    if (asJson) {
      process.stdout.write(`${JSON.stringify(entries, null, 2)}\n`);
      return;
    }

    console.log('Available tasks:\n');
    for (const entry of entries) {
      const aliasStr = entry.alias ? ` (alias: ${entry.alias})` : '';
      const flags = entry.prompts.map((p) => `--${p.key}${p.isOptional ? '?' : ''}`).join(' ');
      console.log(`  ${entry.name}${aliasStr}${flags ? `  ${flags}` : ''}`);
      entry.description && console.log(`      ${entry.description}`);
    }
    console.log(
      '\nUsage: pnpm run run <name|alias> [--flag=value] [--no-interactive] [--help] [--list] [--json]',
    );
  };

  printTaskHelp = (entryName: string, entry: CliRegistryModel, asJson: boolean): void => {
    const payload = {
      alias: this.getAliasFor(entryName),
      description: entry.description,
      name: entryName,
      pathname: entry.pathname,
      prompts: (entry.prompts ?? []).map((p) => ({
        defaultValue: p.defaultValue,
        isOptional: Boolean(p.isOptional),
        key: p.key,
        options: p.options?.map((o) => o.id),
        type: p.type,
      })),
    };

    if (asJson) {
      process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
      return;
    }

    console.log(`task: ${payload.name}${payload.alias ? ` (alias: ${payload.alias})` : ''}`);
    payload.description && console.log(payload.description);
    console.log(`source: ${payload.pathname}`);
    if (payload.prompts.length) {
      console.log('\nParameters:');
      for (const p of payload.prompts) {
        const opt = p.isOptional ? ' (optional)' : ' (required)';
        const choices = p.options?.length
          ? ` [${p.options.slice(0, 8).join(', ')}${p.options.length > 8 ? ', ...' : ''}]`
          : '';
        console.log(`  --${p.key}${opt}${choices}`);
      }
    } else {
      console.log('\nParameters: none required');
    }
    console.log(
      '\nGlobal flags: --app=<pkg> --environment=<env> --root=<dir> --no-interactive --yes --json',
    );
  };

  register = (name: string, params: CliRegistryModel): void => {
    this._registry[name] = params;

    // explicit aliases are declared by the task itself: they must be unique and win over derived ones
    if (params.alias) {
      const owner = this._aliases[params.alias];
      if (owner && owner !== name && this._explicitAliases.has(params.alias)) {
        throw new InvalidArgumentError(
          `Duplicate alias "${params.alias}" declared by "${name}" and "${owner}"`,
        );
      }
      this._aliases[params.alias] = name;
      this._explicitAliases.add(params.alias);
      return;
    }

    const alias = kebabCase(name)
      .split('-')
      .map((p) => p.charAt(0))
      .join('');
    if (!this._aliases[alias]) {
      this._aliases[alias] = name;
    } else {
      logger.debug(`alias ${alias} kept for ${this._aliases[alias]} (skipped for ${name})`);
    }
  };

  run = async (name?: string): Promise<void> => {
    const args = parseArgs<CliMetaArgsModel>();
    const isJson = Boolean(args.json);

    if (args.noInteractive || args['no-interactive'] || args.yes) {
      process.env.TOOL_TASK_NO_INTERACTIVE = '1';
    }

    if (name === '--list' || args.list) {
      this.printList(isJson);
      return;
    }

    if (
      name === '--help' ||
      name === '-h' ||
      ((!name || name.startsWith('-')) && (args.help || args.h))
    ) {
      this.printList(isJson);
      return;
    }

    const isNameMissing = !name || name.startsWith('-');
    if (
      isNameMissing &&
      (process.env.TOOL_TASK_NO_INTERACTIVE === '1' ||
        process.env.CI === 'true' ||
        process.env.CI === '1' ||
        !process.stdin.isTTY)
    ) {
      this.printList(isJson);
      throw new InvalidArgumentError('Missing task name (see the list above)');
    }

    let nameF =
      name && !name.startsWith('-')
        ? name
        : (
            await prompt<{ task: string }>([
              { key: 'task', options: Object.keys(this.registry).map((v) => ({ id: v })) },
            ])
          ).task;

    nameF = this._aliases[nameF] ?? nameF;
    const v = this.registry[nameF] ?? this.registry[kebabCase(nameF)];
    if (!v) {
      throw new NotFoundError(nameF);
    }

    if (args.help || args.h) {
      this.printTaskHelp(nameF, v, isJson);
      return;
    }

    const { func } = v;
    const {
      environment,
      h: _h,
      help: _help,
      json: _json,
      list: _list,
      'no-interactive': _noInteractiveHyphen,
      noInteractive: _noInteractive,
      root,
      workers,
      yes: _yes,
      ...rest
    } = args;
    const { name: appName } = packageInfo();
    const context: ExecutionContextModel = {
      app: args.app,
      environment,
      overrides: { APP_NAME: appName },
      root,
    };
    if (workers) {
      await Promise.all(Array.from({ length: toNumber(workers) }, () => func(rest, context)));
    } else {
      await func(rest, context);
    }
  };
}
