import { useQuery } from '@lib/frontend/data/hooks/useQuery/useQuery';
import { useQueryClient } from '@lib/frontend/data/hooks/useQueryClient/useQueryClient';
import {
  type UseGraphqlSseModel,
  type UseGraphqlSseParamsModel,
} from '@lib/frontend/http/hooks/useGraphqlSse/useGraphqlSse.models';
import { useSse } from '@lib/frontend/http/hooks/useSse/useSse';
import { cleanObject } from '@lib/shared/core/utils/cleanObject/cleanObject';
import { GRAPHQL_OPERATION } from '@lib/shared/graphql/graphql.constants';
import { formatQuery } from '@lib/shared/graphql/utils/formatQuery/formatQuery';
import { type GraphqlHttpResponseModel } from '@lib/shared/graphql/utils/graphqlQuery/graphqlQuery.models';
import { useMemo } from 'react';

export const useGraphqlSse = <
  TResult,
  TParams,
  TName extends string = string,
  TStreaming extends boolean = false,
>({
  fields,
  getHeaders,
  id,
  isStreaming,
  name,
  onData,
  onError,
  params,
  uri,
  variables,
}: UseGraphqlSseParamsModel<TResult, TParams, TName, TStreaming>): UseGraphqlSseModel<
  TResult,
  TStreaming
> => {
  const queryClient = useQueryClient();
  const paramsF = useMemo(
    () => ({
      query: formatQuery<TResult, TParams, TName>({
        fields,
        name,
        operation: GRAPHQL_OPERATION.SUBSCRIPTION,
        params,
      }),
      variables: variables && cleanObject(variables),
    }),
    [fields, name, params, variables],
  );
  const { isOpen } = useSse({
    getHeaders,
    handlers: {
      next: (e: GraphqlHttpResponseModel<TResult, TName>, onClose) => {
        const error = e?.errors?.[0];
        if (error) {
          onError?.(new Error(error.message));
          return;
        }
        const data = (e?.data?.[name] as TResult) ?? null;
        onData?.(data, onClose);
        void queryClient.set(
          [id, paramsF],
          isStreaming ? (prev?: Array<TResult>) => [...(prev ?? []), data] : data,
        );
      },
    },
    isActive: true,
    onError,
    uri: { ...uri, params: paramsF },
  });

  const { data } = useQuery(
    id,
    async () => (isStreaming ? ([] as Array<TResult>) : null),
    paramsF,
    { initialData: isStreaming ? [] : null },
  );

  return {
    data,
    isOpen,
  } as UseGraphqlSseModel<TResult, TStreaming>;
};
