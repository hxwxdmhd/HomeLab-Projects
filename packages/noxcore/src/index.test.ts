import request from 'supertest';
import app from './app';
import pkg from '../package.json';

describe('health endpoints', () => {
  it('reports ok status', async () => {
    const res = await request(app).get('/health');
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ status: 'ok' });
  });

  it('returns version information', async () => {
    const res = await request(app).get('/health/version');
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ version: pkg.version });
  });
});

describe('plugin system', () => {
  it('loads echo plugin', async () => {
    const res = await request(app).get('/plugins/echo');
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ message: 'echo' });
  });
});

describe('product registry', () => {
  it('preserves all entries across five products', async () => {
    const products = await request(app).get('/api/products');
    const projects = await request(app).get('/api/projects?limit=200');
    expect(products.status).toBe(200);
    expect(products.body.items).toHaveLength(5);
    expect(products.body.items.reduce((n: number, p: { project_count: number }) => n + p.project_count, 0)).toBe(projects.body.total);
    expect(projects.body.items).toHaveLength(projects.body.total);
    expect(new Set(projects.body.items.map((p: { id: string }) => p.id)).size).toBe(projects.body.total);
    expect(projects.body.items.some((p: { id: string }) => p.id === 'NEW-43')).toBe(true);
  });
  it('filters projects and reports catalog state honestly', async () => {
    const res = await request(app).get('/api/projects?product=operations&q=compose-guardian');
    expect(res.status).toBe(200);
    expect(res.body.total).toBe(1);
    expect(res.body.items[0].evidence.runtime_verified).toBe(false);
  });
  it.each(['/api/projects?limit=201', '/api/projects?limit=', '/api/projects?limit=1e2', '/api/projects?product=missing', '/api/projects?q[x]=bad', '/api/projects?offset=-1'])('rejects invalid query %s', async (url) => {
    expect((await request(app).get(url)).status).toBe(400);
  });
  it('returns a project by stable ID and 404 for unknown IDs', async () => {
    expect((await request(app).get('/api/projects/ADM-02')).body.name).toBe('compose-guardian');
    expect((await request(app).get('/api/projects/unknown')).status).toBe(404);
  });
  it('exposes workflow definitions without activating them', async () => {
    const res = await request(app).get('/api/workflows');
    expect(res.status).toBe(200);
    expect(res.body.active).toBe(false);
  });
});

