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
