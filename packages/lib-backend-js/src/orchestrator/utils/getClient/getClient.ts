import { Client } from '@lib/backend/orchestrator/utils/Client/Client';
import { type ClientModel } from '@lib/backend/orchestrator/utils/Client/Client.models';
import {
  type GetClientModel,
  type GetClientParamsModel,
} from '@lib/backend/orchestrator/utils/getClient/getClient.models';
import { Container } from '@lib/shared/core/utils/Container/Container';

export const getClient = async ({ id }: GetClientParamsModel = {}): Promise<GetClientModel> => {
  const idF = id ?? 'client';
  let client: ClientModel | undefined;
  try {
    client = Container.get(Client, idF);
  } catch {}
  if (!client) {
    client = new Client({ id: idF });
    Container.set(Client, client, idF);
  }
  await client.initialize();
  return client;
};
