// https://<environment>.env.<region>.restate.cloud:9070
export const _ADMIN_URL = /^https:\/\/(\w+)\.env\.([\w.-]+)\.restate\.cloud(?::\d+)?$/;

// constant end of the address of a worker that connects to Restate
export const _CONNECT_PATH = '/http/in-process/9080/';
