import { Express } from 'express';

interface EchoOptions {
  message?: string;
}

export function register(app: Express, options: EchoOptions = {}) {
  const msg = options.message ?? 'echo';
  app.get('/plugins/echo', (_req, res) => {
    res.json({ message: msg });
  });
}
