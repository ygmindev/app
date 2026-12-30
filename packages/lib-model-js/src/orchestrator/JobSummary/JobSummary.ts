import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { type JOB_STATUS, type JOB_TYPE } from '@lib/model/orchestrator/Job/Job.constants';
import { JOB_SUMMARY_RESOURCE_NAME } from '@lib/model/orchestrator/JobSummary/JobSummary.constants';
import { type JobSummaryModel } from '@lib/model/orchestrator/JobSummary/JobSummary.models';
import { Resource } from '@lib/model/resource/Resource/Resource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withEntity({ name: JOB_SUMMARY_RESOURCE_NAME })
export class JobSummary extends Resource() implements JobSummaryModel {
  @withField({ isOptional: true, type: DATA_TYPE.DATE })
  lastRunAt?: Date;

  @withField({ isOptional: true })
  lastRunStatus?: JOB_STATUS;

  @withField()
  name!: string;

  @withField()
  type!: JOB_TYPE;
}
