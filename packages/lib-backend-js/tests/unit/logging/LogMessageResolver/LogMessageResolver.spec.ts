import { authorize } from '@lib/backend/auth/utils/authorize/authorize';
import { JwtImplementation } from '@lib/backend/auth/utils/JwtImplementation/JwtImplementation';
import { type RequestContextModel } from '@lib/config/api/api.models';
import { LogMessageResolver } from '@lib/model/logging/LogMessage/LogMessageResolver/LogMessageResolver';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { PubSub } from '@lib/shared/core/utils/PubSub/PubSub';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { type ExecutionResult, type GraphQLSchema, parse, subscribe } from 'graphql';
import {
  buildSchemaSync,
  type ContainerType,
  type PubSub as PubSubModel,
  Query,
  Resolver,
} from 'type-graphql';

const { displayName } = withTest({ LogMessageResolver });

// a schema needs at least one query
@Resolver()
class PingResolver {
  @Query(() => String)
  ping(): string {
    return 'pong';
  }
}

describe(displayName, () => {
  const pubSubSubscribe = jest.fn();
  const verifyToken = jest.fn();
  let schema: GraphQLSchema;

  const open = async (
    context: RequestContextModel,
  ): Promise<AsyncGenerator<ExecutionResult> | ExecutionResult> =>
    subscribe({
      contextValue: context,
      document: parse(
        'subscription { LogMessageSubscribe(input: { id: "job" }) { result { message } } }',
      ),
      schema,
    }) as Promise<AsyncGenerator<ExecutionResult> | ExecutionResult>;

  beforeAll(() => {
    Container.set(PubSub, { publish: jest.fn(), subscribe: pubSubSubscribe } as unknown as PubSub);
    Container.set(JwtImplementation, { verifyToken } as unknown as JwtImplementation);
    // built once: type-graphql registers the parameters again on every build
    schema = buildSchemaSync({
      authChecker: ({ context }, roles) =>
        authorize({ context: context as RequestContextModel, roles }),
      container: Container as unknown as ContainerType,
      nullableByDefault: true,
      pubSub: Container.get(PubSub) as unknown as PubSubModel,
      resolvers: [LogMessageResolver, PingResolver],
      validate: false,
    });
  });

  beforeEach(() => {
    pubSubSubscribe.mockReset().mockImplementation(async () =>
      (async function* () {
        yield { _id: 'log', message: 'hello' };
      })(),
    );
    verifyToken.mockReset();
  });

  test.each([
    ['without a token', {}],
    ['with an invalid token', { token: { access: 'Bearer bad' } }],
  ])('does not open the stream %s', async (_name, context) => {
    verifyToken.mockResolvedValue(null);
    const result = (await open(context)) as ExecutionResult;
    expect(result.errors).toHaveLength(1);
    expect(pubSubSubscribe).not.toHaveBeenCalled();
  });

  test('streams the logs of a job to a signed in user', async () => {
    verifyToken.mockResolvedValue({ _id: 'user' });
    const result = (await open({
      token: { access: 'Bearer good' },
    })) as AsyncGenerator<ExecutionResult>;
    expect(pubSubSubscribe).toHaveBeenCalledWith('LogMessage.job');
    expect((await result.next()).value).toEqual({
      data: { LogMessageSubscribe: { result: { message: 'hello' } } },
    });
  });
});
