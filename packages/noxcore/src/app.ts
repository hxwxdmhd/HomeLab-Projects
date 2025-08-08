import express from 'express';
import pkg from '../package.json';

const app = express();

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.get('/health/version', (_req, res) => {
  res.json({ version: pkg.version });
});

export default app;
