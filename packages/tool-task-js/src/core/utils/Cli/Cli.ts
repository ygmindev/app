import { withEnvironment } from '@lib/backend/environment/utils/withEnvironment/withEnvironment';
import { fileInfo } from '@lib/backend/file/utils/fileInfo/fileInfo';
import { fromGlobs } from '@lib/backend/file/utils/fromGlobs/fromGlobs';
import { fromPackages } from '@lib/backend/file/utils/fromPackages/fromPackages';
import { fromRoot } from '@lib/backend/file/utils/fromRoot/fromRoot';
import { getAppRoot } from '@lib/backend/file/utils/getAppRoot/getAppRoot';
import { joinPaths } from '@lib/backend/file/utils/joinPaths/joinPaths';
import { withDir } from '@lib/backend/file/utils/withDir/withDir';
import { taskConfig } from '@lib/config/task/task';
import { type ExecutionContextModel } from '@lib/model/orchestrator/ExecutionContext/ExecutionContext.models';
import { type PromptArrayModel } from '@lib/model/orchestrator/Prompt/Prompt.models';
import { WORKFLOW_EXECUTION } from '@lib/model/orchestrator/Workflow/Workflow.constants';
import { WORKFLOW_STEP_TYPE } from '@lib/model/orchestrator/WorkflowStep/WorkflowStep.constants';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { NotFoundError } from '@lib/shared/core/errors/NotFoundError/NotFoundError';
import { Bootstrappable } from '@lib/shared/core/utils/Bootstrappable/Bootstrappable';
import { cleanObject } from '@lib/shared/core/utils/cleanObject/cleanObject.base';
import { mapSequence } from '@lib/shared/core/utils/mapSequence/mapSequence';
import { merge } from '@lib/shared/core/utils/merge/merge';
import { packageInfo } from '@lib/shared/core/utils/packageInfo/packageInfo';
import { reduceSequence } from '@lib/shared/core/utils/reduceSequence/reduceSequence';
import { logger } from '@lib/shared/logging/utils/Logger/Logger';
import { type TaskModel } from '@tool/task/core/utils/buildTask/buildTask.models';
import { type CliModel, type CliRegistryModel } from '@tool/task/core/utils/Cli/Cli.models';
import { parseArgs } from '@tool/task/core/utils/parseArgs/parseArgs';
import { prompt } from '@tool/task/core/utils/prompt/prompt';
import { type BuildWorkflowParamsModel } from '@tool/task/orchestrator/utils/buildWorkflow/buildWorkflow.models';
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
    const { taskExtension, workflowExtension } = taskConfig.params();

    const taskPathnames = fromGlobs([joinPaths(['src/**/*'], { extension: taskExtension })], {
      isAbsolute: true,
      root: fromPackages('tool-task-js'),
    });

    // register tasks
    const tasks = await reduceSequence(
      taskPathnames,
      async (result, v) => {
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
          kind: 'task',
          pathname: v,
          prompts: func?.prompts,
        });
        return { ...result, [main]: func };
      },
      {} as Record<string, TaskModel>,
    );

    // register workflows
    const workflowPathnames = fromGlobs(
      [joinPaths(['src/**/*'], { extension: workflowExtension })],
      { isAbsolute: true, root: fromPackages('tool-task-js') },
    );
    for (const pathname of workflowPathnames) {
      const { dirname, main } = fileInfo(pathname);
      const { execution, prompts, steps } = (
        (await import(`${dirname}/${main}`)) as Record<
          string,
          BuildWorkflowParamsModel<unknown, unknown>
        >
      )[main];
      const func = async (params: unknown, context?: ExecutionContextModel): Promise<unknown> => {
        let paramsF = params ?? {};
        const promptsF = prompts?.filter((v) => !(v.key in (paramsF as object)));
        promptsF?.length && (paramsF = { ...paramsF, ...(await prompt(promptsF)) });
        const executions = steps(paramsF, context).map((s) => async () => {
          const funcF =
            s.type === WORKFLOW_STEP_TYPE.WORKFLOW ? this._registry[s.name].func : tasks[s.name];
          const stepParams = cleanObject({ ...(paramsF ?? {}), ...(s.params ?? {}) });
          let stepContext = cleanObject({ ...(context ?? {}), ...(s.context ?? {}) });
          const pkg =
            stepContext?.root ?? (stepContext?.app ? await getAppRoot(stepContext.app) : undefined);
          const rootF = pkg ?? fromRoot();
          if (pkg) {
            stepContext = merge([stepContext, { overrides: { PKG_NAME: fileInfo(rootF).main } }]);
          }
          return withDir(rootF, async () =>
            withEnvironment(
              {
                app: stepContext?.app,
                environment: stepContext?.environment,
                overrides: stepContext?.overrides,
              },
              async () => funcF(stepParams, stepContext),
            ),
          );
        });
        return execution === WORKFLOW_EXECUTION.PARALLEL
          ? Promise.all(executions.map((v) => v()))
          : mapSequence(executions);
      };

      this.register(main, { func, kind: 'workflow', pathname, prompts });
    }
  };

  printList = (asJson: boolean): void => {
    const entries = Object.entries(this._registry)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([entryName, meta]) => ({
        alias: this.getAliasFor(entryName),
        description: meta.description,
        kind: meta.kind ?? 'task',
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

    console.log('Available tasks and workflows:\n');
    for (const entry of entries) {
      const aliasStr = entry.alias ? ` (alias: ${entry.alias})` : '';
      const flags = entry.prompts.map((p) => `--${p.key}${p.isOptional ? '?' : ''}`).join(' ');
      console.log(`  [${entry.kind}] ${entry.name}${aliasStr}${flags ? `  ${flags}` : ''}`);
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
      kind: entry.kind ?? 'task',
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

    console.log(
      `${payload.kind}: ${payload.name}${payload.alias ? ` (alias: ${payload.alias})` : ''}`,
    );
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
      throw new InvalidArgumentError('Missing task or workflow name (see the list above)');
    }

    let nameF =
      name && !name.startsWith('-')
        ? name
        : (
            await prompt<{ workflow: string }>([
              { key: 'workflow', options: Object.keys(this.registry).map((v) => ({ id: v })) },
            ])
          ).workflow;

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
      queue,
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
      queue,
      root,
    };
    if (workers) {
      await Promise.all(Array.from({ length: toNumber(workers) }, () => func(rest, context)));
    } else {
      await func(rest, context);
    }
  };
}
