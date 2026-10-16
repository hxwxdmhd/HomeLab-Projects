import express from 'express';
import pkg from '../package.json';
import { loadPlugins } from './plugins';
import { listProjects, getProject, listProducts, listWorkflows } from '@homelab/product-platform';

const app = express();

loadPlugins(app);

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.get('/health/version', (_req, res) => {
  res.json({ version: pkg.version });
});

app.get('/api/products', (_req, res) => {
  res.json({ items: listProducts() });
});

app.get('/api/projects', (req, res) => {
  try {
    for (const key of ['product', 'q', 'limit', 'offset']) {
      if (req.query[key] !== undefined && typeof req.query[key] !== 'string') {
        throw new RangeError('Query parameters must be single text values');
      }
    }
    const numeric = (key: string, fallback: number) => {
      const value = req.query[key];
      if (value === undefined) return fallback;
      if (!/^\d+$/.test(value as string)) throw new RangeError(key + ' must be an integer');
      return Number(value);
    };
    res.json(listProjects({
      product: req.query.product as string | undefined,
      q: req.query.q as string | undefined,
      limit: numeric('limit', 50), offset: numeric('offset', 0)
    }));
  } catch (error) {
    if (error instanceof RangeError) {
      res.status(400).json({ error: error.message });
      return;
    }
    res.status(500).json({ error: 'Catalog unavailable' });
  }
});

app.get('/api/projects/:id', (req, res) => {
  const project = getProject(req.params.id);
  if (!project) { res.status(404).json({ error: 'Project not found' }); return; }
  res.json(project);
});

app.get('/api/workflows', (_req, res) => {
  res.json(listWorkflows());
});

export default app;

