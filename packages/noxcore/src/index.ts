import express from 'express';
import pkg from '../package.json';

const app = express();

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.get('/health/version', (_req, res) => {
  res.json({ version: pkg.version });
});

const port = process.env.PORT || 3000;
if (process.env.NODE_ENV !== 'test') {
  app.listen(port, () => {
    console.log(`NoxCore listening on port ${port}`);
  });
}

export default app;
