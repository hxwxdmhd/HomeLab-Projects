import express from 'express';
import { loadPlugins } from './index';

jest.mock('synthetic-named-plugin', () => ({ register: jest.fn() }), { virtual: true });
jest.mock('synthetic-default-plugin', () => ({
  default: { register: jest.fn() }
}), { virtual: true });
jest.mock('synthetic-invalid-plugin', () => ({}), { virtual: true });
jest.mock('synthetic-throwing-plugin', () => ({
  register: () => { throw new Error('synthetic registration failure'); }
}), { virtual: true });

describe('loadPlugins', () => {
  afterEach(() => {
    jest.restoreAllMocks();
    jest.clearAllMocks();
  });

  it('returns an empty list when no plugins are configured', () => {
    expect(loadPlugins(express(), {})).toEqual([]);
  });

  it('loads an external named export synchronously and forwards its options', () => {
    const app = express();
    const options = { message: 'synthetic message' };
    const plugin = require('synthetic-named-plugin');

    expect(loadPlugins(app, { 'synthetic-named-plugin': options }))
      .toEqual(['synthetic-named-plugin']);
    expect(plugin.register).toHaveBeenCalledWith(app, options);
  });

  it('supports an external default export', () => {
    const app = express();
    const plugin = require('synthetic-default-plugin');

    expect(loadPlugins(app, { 'synthetic-default-plugin': {} }))
      .toEqual(['synthetic-default-plugin']);
    expect(plugin.default.register).toHaveBeenCalledWith(app, {});
  });

  it('skips missing, invalid and throwing plugins and continues loading', () => {
    const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});

    expect(loadPlugins(express(), {
      'synthetic-missing-plugin': {},
      'synthetic-invalid-plugin': {},
      'synthetic-throwing-plugin': {},
      'synthetic-named-plugin': {}
    })).toEqual(['synthetic-named-plugin']);
    expect(warn).toHaveBeenCalledTimes(3);
    expect(warn.mock.calls[0][0]).toBe('Failed to import plugin synthetic-missing-plugin:');
    expect(warn.mock.calls[1][0]).toBe('Plugin synthetic-invalid-plugin does not export a register() function');
    expect(warn.mock.calls[2][0]).toBe('Failed to load plugin synthetic-throwing-plugin:');
  });
});
