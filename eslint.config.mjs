import { existsSync, readdirSync, readFileSync } from 'fs';
import { createJiti } from 'jiti';
import { dirname, join } from 'path';
import { fileURLToPath } from 'url';

const rootDir = dirname(fileURLToPath(import.meta.url));
const packagesDir = join(rootDir, 'packages');
const alias = {};

for (const dir of readdirSync(packagesDir)) {
  const pkgJsonPath = join(packagesDir, dir, 'package.json');
  if (existsSync(pkgJsonPath)) {
    const pkg = JSON.parse(readFileSync(pkgJsonPath, 'utf8'));
    if (typeof pkg.name === 'string' && pkg.name.startsWith('@')) {
      alias[pkg.name] = join(packagesDir, dir, 'src');
    }
  }
}

const jiti = createJiti(import.meta.url, { alias });
const config = await jiti.import('./packages/lib-config-js/src/node/lint/eslint.config.ts', {
  default: true,
});

export default config;
