import {
  _SCHEDULER,
  _SCHEDULER_STATE,
  _SCHEDULER_TICK,
} from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler.constants';
import {
  type _BuildSchedulerModel,
  type _BuildSchedulerParamsModel,
  type _SchedulerStateModel,
  type _SchedulerTickModel,
} from '@lib/backend/orchestrator/utils/buildScheduler/_buildScheduler.models';
import { type ScheduleModel } from '@lib/backend/orchestrator/utils/buildScheduler/buildScheduler.models';
import { _WORKFLOW_RUN } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.constants';
import { type _WorkflowInputModel } from '@lib/backend/orchestrator/utils/buildWorkflow/_buildWorkflow.models';
import {
  WORKFLOW_INTERVAL_DEFAULT,
  WORKFLOW_RETRY_DEFAULT,
} from '@lib/backend/orchestrator/utils/buildWorkflow/buildWorkflow.constants';
import { object, type ObjectContext, serde } from '@restatedev/restate-sdk';
import { CronExpressionParser } from 'cron-parser';

const plan = async (
  ctx: ObjectContext,
  { cron, timezone }: ScheduleModel,
  previous = 0,
): Promise<void> => {
  const now = await ctx.date.now();
  // a tick that fires slightly early must not plan the same time again
  const currentDate = new Date(Math.max(now, previous));
  const next = CronExpressionParser.parse(cron, { currentDate, tz: timezone }).next().getTime();
  const token = ctx.rand.uuidv4();
  ctx.set<_SchedulerStateModel>(_SCHEDULER_STATE, { cron, next, timezone, token });
  ctx.genericSend<_SchedulerTickModel>({
    delay: next - now,
    inputSerde: serde.json as never,
    key: ctx.key,
    method: _SCHEDULER_TICK,
    parameter: { token },
    service: _SCHEDULER,
  });
};

/** One object per scheduled workflow, that sends itself a delayed call for each next run. */
export const _buildScheduler = ({
  createJob,
  schedules,
}: _BuildSchedulerParamsModel): _BuildSchedulerModel => {
  const getSchedule = (ctx: ObjectContext): ScheduleModel | undefined =>
    schedules.find(({ workflow }) => workflow === ctx.key);

  return object({
    handlers: {
      sync: async (ctx: ObjectContext): Promise<void> => {
        const schedule = getSchedule(ctx);
        if (!schedule) {
          ctx.clear(_SCHEDULER_STATE);
          return;
        }
        const state = await ctx.get<_SchedulerStateModel>(_SCHEDULER_STATE);
        if (state?.cron === schedule.cron && state.timezone === schedule.timezone) return;
        await plan(ctx, schedule);
      },

      tick: async (ctx: ObjectContext, { token }: _SchedulerTickModel): Promise<void> => {
        const state = await ctx.get<_SchedulerStateModel>(_SCHEDULER_STATE);
        if (state?.token !== token) return;
        const schedule = getSchedule(ctx);
        if (!schedule) {
          ctx.clear(_SCHEDULER_STATE);
          return;
        }
        // planned first, so that a failure below does not end the schedule
        await plan(ctx, schedule, state.next);

        const id = await ctx.run('createJob', async () => createJob(ctx.key), {
          initialRetryInterval: WORKFLOW_INTERVAL_DEFAULT,
          maxRetryAttempts: WORKFLOW_RETRY_DEFAULT,
        });
        ctx.genericSend<_WorkflowInputModel>({
          inputSerde: serde.json as never,
          key: id,
          method: _WORKFLOW_RUN,
          parameter: { params: {} },
          service: ctx.key,
        });
      },
    },
    name: _SCHEDULER,
  });
};
