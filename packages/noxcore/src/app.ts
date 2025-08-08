import express from 'express';
import { readFileSync } from 'fs';
import path from 'path';
import pkg from '../package.json';
import { loadPlugins } from './plugins';

const app = express();

let pluginNames: string[] = [];
try {
  const configPath = path.resolve(__dirname, '../../../nox.json');
  const raw = readFileSync(configPath, 'utf-8');
  const config = JSON.parse(raw);
  pluginNames = config.plugins || [];
} catch {
  // ignore missing config
}

loadPlugins(app, pluginNames);

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.get('/health/version', (_req, res) => {
  res.json({ version: pkg.version });
});

export default app;
