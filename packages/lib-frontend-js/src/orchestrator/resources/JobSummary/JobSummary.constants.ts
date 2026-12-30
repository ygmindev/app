import { type ResourceParamsModel } from '@lib/frontend/resource/resource.models';
import { JOB_SUMMARY_RESOURCE_NAME } from '@lib/model/orchestrator/JobSummary/JobSummary.constants';
import { type JobSummaryModel } from '@lib/model/orchestrator/JobSummary/JobSummary.models';

export const JOB_SUMMARY_RESOURCE_PARAMS = {
  fields: [{ id: 'lastRunAt' }, { id: 'lastRunStatus' }, { id: 'name' }, { id: 'type' }],
  name: JOB_SUMMARY_RESOURCE_NAME,
} satisfies ResourceParamsModel<JobSummaryModel>;
