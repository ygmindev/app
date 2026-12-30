import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createResourceResolver } from '@lib/backend/resource/utils/createResourceResolver/createResourceResolver';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { JobSummary } from '@lib/model/orchestrator/JobSummary/JobSummary';
import { JOB_SUMMARY_RESOURCE_NAME } from '@lib/model/orchestrator/JobSummary/JobSummary.constants';
import { JobSummaryImplementation } from '@lib/model/orchestrator/JobSummary/JobSummaryImplementation/JobSummaryImplementation';
import { type JobSummaryResolverModel } from '@lib/model/orchestrator/JobSummary/JobSummaryResolver/JobSummaryResolver.models';

@withContainer()
@withResolver({ Resource: () => JobSummary })
export class JobSummaryResolver
  extends createResourceResolver({
    access: { read: ACCESS_LEVEL.PUBLIC },
    name: JOB_SUMMARY_RESOURCE_NAME,
    Resource: () => JobSummary,
    ResourceImplementation: JobSummaryImplementation,
  })
  implements JobSummaryResolverModel {}
