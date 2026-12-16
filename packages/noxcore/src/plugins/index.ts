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
      const pluginPath = path.join(baseDir, name);
      let mod;
      try {
        mod = require(pluginPath);
      } catch {
        try {
          mod = require(name);
        } catch (err) {
          console.warn(`Failed to import plugin ${name}:`, err);
          continue;
        }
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
