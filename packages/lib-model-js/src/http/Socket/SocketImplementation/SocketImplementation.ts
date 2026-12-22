import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { createEntityResourceImplementation } from '@lib/backend/resource/utils/createEntityResourceImplementation/createEntityResourceImplementation';
import { SOCKET_RESOURCE_NAME } from '@lib/model/http/Socket/Socket.constants';
import { Socket } from '@lib/model/http/Socket/Socket.entity';
import { type SocketModel } from '@lib/model/http/Socket/Socket.models';
import { type SocketImplementationModel } from '@lib/model/http/Socket/SocketImplementation/SocketImplementation.models';

@withContainer()
export class SocketImplementation
  extends createEntityResourceImplementation<SocketModel>({
    name: SOCKET_RESOURCE_NAME,
    Resource: Socket,
  })
  implements SocketImplementationModel {}
