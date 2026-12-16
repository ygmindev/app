import { type ServerParamsModel } from '@lib/backend/server/utils/Server/Server.models';
import { type GraphqlConfigModel } from '@lib/config/graphql/graphql.models';

export type ServerConfigModel = ServerParamsModel<Array<unknown>> & {
  cors?: {
    allowedHeaders?: Array<string>;
    allowedOrigins?: Array<string>;
  };

  entryPathname: string;

  graphqlConfig?: GraphqlConfigModel;
};

export type _ServerConfigModel = ServerConfigModel;
