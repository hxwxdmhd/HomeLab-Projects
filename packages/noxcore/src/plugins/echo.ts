import { Express } from 'express';

export function register(app: Express) {
  app.get('/plugins/echo', (_req, res) => {
    res.json({ message: 'echo' });
  });
}
