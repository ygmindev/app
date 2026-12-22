// TODO: fix?
/* eslint-disable @typescript-eslint/no-require-imports */
require('../../../../lib-shared-js/src/core/utils/nodeRegister/nodeRegister').nodeRegister();
module.exports = require('./telemetry.node').telemetryConfig.config();
