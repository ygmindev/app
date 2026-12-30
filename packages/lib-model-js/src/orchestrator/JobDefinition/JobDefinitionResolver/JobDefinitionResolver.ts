import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createResourceResolver } from '@lib/backend/resource/utils/createResourceResolver/createResourceResolver';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import { JobDefinition } from '@lib/model/orchestrator/JobDefinition/JobDefinition';
import { JOB_DEFINITION_RESOURCE_NAME } from '@lib/model/orchestrator/JobDefinition/JobDefinition.constants';
import { JobDefinitionImplementation } from '@lib/model/orchestrator/JobDefinition/JobDefinitionImplementation/JobDefinitionImplementation';
import { type JobDefinitionResolverModel } from '@lib/model/orchestrator/JobDefinition/JobDefinitionResolver/JobDefinitionResolver.models';

@withContainer()
@withResolver({ Resource: () => JobDefinition })
export class JobDefinitionResolver
  extends createResourceResolver({
    access: { read: ACCESS_LEVEL.PUBLIC },
    name: JOB_DEFINITION_RESOURCE_NAME,
    Resource: () => JobDefinition,
    ResourceImplementation: JobDefinitionImplementation,
  })
  implements JobDefinitionResolverModel {}
