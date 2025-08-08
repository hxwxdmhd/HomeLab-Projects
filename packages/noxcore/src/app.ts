import express from 'express';
import pkg from '../package.json';
import { loadPlugins } from './plugins';

const app = express();

loadPlugins(app);

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.get('/health/version', (_req, res) => {
  res.json({ version: pkg.version });
});

export default app;
