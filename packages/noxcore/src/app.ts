import express from 'express';
import { readFileSync } from 'fs';
import path from 'path';
import pkg from '../package.json';
import { loadPlugins } from './plugins';

const app = express();

let pluginConfigs: Record<string, unknown> = {};
try {
  const configPath = path.resolve(__dirname, '../../../nox.json');
  const raw = readFileSync(configPath, 'utf-8');
  const config = JSON.parse(raw);
  pluginConfigs = config.plugins || {};
} catch {
} catch (error) {
  console.warn('Failed to load nox.json configuration:', error instanceof Error ? error.message : error);
}

const loadedPlugins = loadPlugins(app, pluginConfigs);

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.get('/health/version', (_req, res) => {
  res.json({ version: pkg.version });
});

app.get('/plugins', (_req, res) => {
  res.json({ plugins: loadedPlugins });
});

export default app;
