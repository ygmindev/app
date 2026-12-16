import { createLambdaHandler } from '@lib/backend/serverless/utils/createLambdaHandler/createLambdaHandler';
import {
  LAMBDA_PLUGIN,
  LAMBDA_TYPE,
} from '@lib/backend/serverless/utils/createLambdaHandler/createLambdaHandler.constants';
import { SocketImplementation } from '@lib/model/http/Socket/SocketImplementation/SocketImplementation';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { HTTP_STATUS_CODE } from '@lib/shared/http/http.constants';

export const main = createLambdaHandler({
  handler: async ({ body, context }) => {
    const socketImplementation = Container.get(SocketImplementation);
    const { pathname, user } = context;
    switch (pathname) {
      case '$connect': {
        if (user && context.requestId) {
          await socketImplementation.create({
            form: { connections: [context.requestId], name: 'test' },
          });
        }
        return {
          body: { message: 'success' },
          statusCode: HTTP_STATUS_CODE.OK,
        };
      }
      case '$disconnect': {
        await socketImplementation.remove({
          filter: [{ field: 'connectionId', value: context.requestId }],
        });
        return {
          body: { message: 'success' },
          statusCode: HTTP_STATUS_CODE.OK,
        };
      }
      default: {
        const { result } = await socketImplementation.get({
          filter: [{ field: 'name', value: 'test' }],
        });
        return {
          body,
          requestId: '',
        };
      }
    }
  },
  plugins: [LAMBDA_PLUGIN.AUTHENTICATION],
  type: LAMBDA_TYPE.WEBSOCKET,
});
