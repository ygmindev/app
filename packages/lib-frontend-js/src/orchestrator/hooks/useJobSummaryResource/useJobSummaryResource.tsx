import { type UseJobSummaryResourceModel } from '@lib/frontend/orchestrator/hooks/useJobSummaryResource/useJobSummaryResource.models';
import { JOB_SUMMARY_RESOURCE_PARAMS } from '@lib/frontend/orchestrator/resources/JobSummary/JobSummary.constants';
import { useResource } from '@lib/frontend/resource/hooks/useResource/useResource';
import { type JobSummaryModel } from '@lib/model/orchestrator/JobSummary/JobSummary.models';

export const useJobSummaryResource = (): UseJobSummaryResourceModel =>
  useResource<JobSummaryModel>({
    ...JOB_SUMMARY_RESOURCE_PARAMS,
  });
