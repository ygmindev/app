import { graphqlConfig as configBase } from '@lib/config/graphql/graphql.base';

// package.json sits outside src, so no workspace alias reaches it
// eslint-disable-next-line no-restricted-imports
import { name } from '../../package.json';

export const graphqlConfig = configBase.extend(() => ({
  resolvers: [],

  schemaFilename: `${name}.gql`,
}));
