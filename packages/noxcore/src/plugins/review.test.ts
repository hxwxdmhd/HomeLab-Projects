import express from 'express';
import { mkdtempSync, writeFileSync, rmSync } from 'fs';
import path from 'path';
import { loadPlugins } from './index';

jest.mock('synthetic-healthy-plugin', () => ({ register: jest.fn() }), { virtual: true });
jest.mock('synthetic-function-plugin', () => ({ default: jest.fn() }), { virtual: true });
jest.mock('synthetic-mixed-plugin', () => ({ register: true, default: { register: jest.fn() } }), { virtual: true });

describe('review regressions', () => {
  afterEach(() => { jest.restoreAllMocks(); jest.clearAllMocks(); });

  it('supports the documented default register function', () => {
    const app = express();
    const options = { message: 'synthetic' };
    const plugin = require('synthetic-function-plugin');
    expect(loadPlugins(app, { 'synthetic-function-plugin': options })).toEqual(['synthetic-function-plugin']);
    expect(plugin.default).toHaveBeenCalledWith(app, options);
  });

  it('does not let an invalid named export mask a valid default plugin', () => {
    expect(loadPlugins(express(), { 'synthetic-mixed-plugin': {} })).toEqual(['synthetic-mixed-plugin']);
  });

  it.each([
    'throw new Error("synthetic initialization failure")',
    'require("synthetic-missing-dependency")'
  ])('does not substitute an external module when a local plugin fails: %s', source => {
    const dir = mkdtempSync(path.join(__dirname, 'synthetic-review-'));
    const name = `${path.basename(dir)}/plugin`;
    const external = jest.fn();
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
    writeFileSync(path.join(dir, 'plugin.js'), source);
    jest.doMock(name, () => ({ register: external }), { virtual: true });
    try {
      expect(loadPlugins(express(), { [name]: {}, 'synthetic-healthy-plugin': {} })).toEqual(['synthetic-healthy-plugin']);
      expect(external).not.toHaveBeenCalled();
      expect(warn).toHaveBeenCalledTimes(1);
      expect(warn.mock.calls[0][0]).toBe(`Failed to load plugin ${name}:`);
    } finally {
      rmSync(dir, { recursive: true, force: true });
      jest.dontMock(name);
    }
  });
});
