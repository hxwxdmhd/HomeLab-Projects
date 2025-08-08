import { Express } from 'express';
import path from 'path';

export interface NoxPlugin {
  register(app: Express, options?: unknown): void;
}

export function loadPlugins(
  app: Express,
  configs: Record<string, unknown>
): string[] {
  const baseDir = path.join(__dirname);
  const loaded: string[] = [];
  for (const [name, options] of Object.entries(configs)) {
    try {
      let pluginPath = path.join(baseDir, name);
      // eslint-disable-next-line @typescript-eslint/no-var-requires
      let mod;
      try {
        mod = require(pluginPath);
      } catch {
        mod = require(name);
      }
      const candidate: unknown = mod && mod.register ? mod : mod?.default;
      if (candidate && typeof (candidate as NoxPlugin).register === 'function') {
        (candidate as NoxPlugin).register(app, options);
        loaded.push(name);
      } else {
        console.warn(`Plugin ${name} does not export a register() function`);
      }
    } catch (err) {
      console.warn(`Failed to load plugin ${name}:`, err);
    }
  }
  return loaded;
}
