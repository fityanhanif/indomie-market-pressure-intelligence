import { cpSync, existsSync, mkdirSync, rmSync, copyFileSync } from 'node:fs';
import { join } from 'node:path';

const dist = 'dist';
rmSync(dist, { recursive: true, force: true });
mkdirSync(dist, { recursive: true });

for (const dir of ['dashboard', 'data', 'docs']) {
  if (existsSync(dir)) {
    cpSync(dir, join(dist, dir), { recursive: true });
  }
}

for (const file of ['index.html', 'README.md', 'requirements.txt']) {
  if (existsSync(file)) {
    copyFileSync(file, join(dist, file));
  }
}

console.log('Static site built into dist/');
