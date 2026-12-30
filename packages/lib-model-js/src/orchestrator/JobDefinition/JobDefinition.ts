import { withEntity } from '@lib/backend/resource/utils/withEntity/withEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { type JOB_STATUS } from '@lib/model/orchestrator/Job/Job.constants';
import {
  JOB_DEFINITION_RESOURCE_NAME,
  type JOB_DEFINITION_TYPE,
} from '@lib/model/orchestrator/JobDefinition/JobDefinition.constants';
import { type JobDefinitionModel } from '@lib/model/orchestrator/JobDefinition/JobDefinition.models';
import { Resource } from '@lib/model/resource/Resource/Resource';
import { DATA_TYPE } from '@lib/shared/data/data.constants';

@withEntity({ name: JOB_DEFINITION_RESOURCE_NAME })
export class JobDefinition extends Resource() implements JobDefinitionModel {
  @withField({ isOptional: true, type: DATA_TYPE.DATE })
  lastRunAt?: Date;

  @withField({ isOptional: true })
  lastRunStatus?: JOB_STATUS;

  @withField()
  name!: string;

  @withField()
  type!: JOB_DEFINITION_TYPE;
}
