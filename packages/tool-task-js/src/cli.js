#!/usr/bin/env -S npx tsx

import { Cli } from '@tool/task/core/utils/Cli/Cli';

try {
  const cli = new Cli();
  await cli.initialize();
  await cli.run(process.argv[2]);
  process.exit(0);
} catch (error) {
  console.error(error instanceof Error ? error.message : error);
  process.exit(1);
}
