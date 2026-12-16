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
      let resolvedPath: string | undefined;
      let mod;
      try {
        resolvedPath = require.resolve(pluginPath);
      } catch (err) {
        // Only fall back when the local module itself cannot be resolved.
        // A broken local module must not silently load a different package.
        if ((err as NodeJS.ErrnoException).code !== 'MODULE_NOT_FOUND') throw err;
        try {
          mod = require(name);
        } catch (err) {
          console.warn(`Failed to import plugin ${name}:`, err);
          continue;
        }
      }
      if (resolvedPath) mod = require(resolvedPath);
      const candidate: unknown = typeof mod?.register === 'function' ? mod : mod?.default;
      if (typeof candidate === 'function') {
        candidate(app, options);
        loaded.push(name);
      } else if (candidate && typeof (candidate as NoxPlugin).register === 'function') {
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
