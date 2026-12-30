import { type BuildSchedulerParamsModel } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler.models';
import { type ObjectContext, type VirtualObjectDefinition } from '@restatedev/restate-sdk';

export type _BuildSchedulerParamsModel = BuildSchedulerParamsModel;

export type _SchedulerStateModel = {
  cron: string;

  /** ms */
  next: number;

  timezone: string;

  /** identifies the pending tick: earlier ones are ignored */
  token: string;
};

export type _SchedulerTickModel = {
  token: string;
};

export type _SchedulerHandlersModel = {
  sync(ctx: ObjectContext): Promise<void>;
  tick(ctx: ObjectContext, input: _SchedulerTickModel): Promise<void>;
};

export type _BuildSchedulerModel = VirtualObjectDefinition<string, _SchedulerHandlersModel>;
