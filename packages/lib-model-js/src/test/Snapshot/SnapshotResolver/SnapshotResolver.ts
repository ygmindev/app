import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { createEntityResourceResolver } from '@lib/backend/resource/utils/createEntityResourceResolver/createEntityResourceResolver';
import { SNAPSHOT_RESOURCE_NAME } from '@lib/model/test/Snapshot/Snapshot.constants';
import { Snapshot } from '@lib/model/test/Snapshot/Snapshot.entity';
import { type SnapshotModel } from '@lib/model/test/Snapshot/Snapshot.models';
import { SnapshotImplementation } from '@lib/model/test/Snapshot/SnapshotImplementation/SnapshotImplementation';
import { type SnapshotImplementationModel } from '@lib/model/test/Snapshot/SnapshotImplementation/SnapshotImplementation.models';

@withContainer()
@withResolver({ Resource: () => Snapshot })
export class SnapshotResolver
  extends createEntityResourceResolver<SnapshotModel>({
    name: SNAPSHOT_RESOURCE_NAME,
    Resource: () => Snapshot,
    ResourceImplementation: SnapshotImplementation,
  })
  implements SnapshotImplementationModel {}
