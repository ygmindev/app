#!/usr/bin/env -S npx tsx --experimental-vm-modules --disable-warning=ExperimentalWarning

if (process.argv.includes('--json')) {
  for (const method of ['debug', 'info', 'log', 'trace', 'warn']) {
    console[method] = (...args) => console.error(...args);
  }
}

try {
  const { Cli } = await import('@tool/task/core/utils/Cli/Cli');
  const cli = new Cli();
  await cli.initialize();
  await cli.run(process.argv[2]);
  process.exit(0);
} catch (error) {
  console.error(error instanceof Error ? error.message : error);
  process.exit(1);
}
