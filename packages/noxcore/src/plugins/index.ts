import { Express } from 'express';
import { readdirSync } from 'fs';
import path from 'path';

export function loadPlugins(app: Express) {
  const pluginsDir = path.join(__dirname);
  let files: string[] = [];
  try {
    files = readdirSync(pluginsDir).filter(f =>
      f !== 'index.ts' &&
      f !== 'index.js' &&
      !f.endsWith('.d.ts')
    );
  } catch {
    return;
  }
  for (const file of files) {
    const pluginPath = path.join(pluginsDir, file);
    // eslint-disable-next-line @typescript-eslint/no-var-requires
    const plugin = require(pluginPath);
    if (plugin && typeof plugin.register === 'function') {
      plugin.register(app);
    }
  }
}
