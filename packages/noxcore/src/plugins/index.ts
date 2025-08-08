import { Express } from 'express';
import path from 'path';

export function loadPlugins(app: Express, names: string[]) {
  const baseDir = path.join(__dirname);
  for (const name of names) {
    try {
      const pluginPath = path.join(baseDir, name);
      // eslint-disable-next-line @typescript-eslint/no-var-requires
      const plugin = require(pluginPath);
      if (plugin && typeof plugin.register === 'function') {
        plugin.register(app);
      }
    } catch (err) {
      console.warn(`Failed to load plugin ${name}:`, err);
    }
  }
}
