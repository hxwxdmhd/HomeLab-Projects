import request from 'supertest';
import { readFileSync } from 'fs';
import path from 'path';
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
  it('loads echo plugin with configured message', async () => {
    const res = await request(app).get('/plugins/echo');
    const configPath = path.resolve(__dirname, '../../../nox.json');
    const config = JSON.parse(readFileSync(configPath, 'utf-8'));
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ message: config.plugins.echo.message });
  });

  it('reports loaded plugins', async () => {
    const res = await request(app).get('/plugins');
    expect(res.status).toBe(200);
    expect(res.body).toEqual({ plugins: ['echo'] });
  });
});
