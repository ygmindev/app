import { type JobModel } from '@lib/model/orchestrator/Job/Job.models';
import { type GraphqlQueryParamsFieldsModel } from '@lib/shared/graphql/utils/graphqlQuery/graphqlQuery.models';

export const JOB_FIELDS = ['_id'] satisfies GraphqlQueryParamsFieldsModel<JobModel>;
