import cors from '@fastify/cors';
import { type _CorsPluginModel } from '@lib/backend/server/utils/Server/plugins/corsPlugin/_corsPlugin.models';

export const _corsPlugin: _CorsPluginModel = async (server, { headers, origins }) => {
  // `origin: true` reflects the request Origin so credentialed browser calls work.
  // A literal `*` is rejected by browsers when `credentials: 'include'` is set.
  const allowAll = origins.length === 1 && origins[0] === '*';
  await server._app.register(cors, {
    allowedHeaders: headers,
    credentials: true,
    origin: allowAll ? true : origins,
  });
};
