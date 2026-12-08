'use strict';
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const read = file => JSON.parse(fs.readFileSync(path.join(root, file), 'utf8'));
const catalog = read('catalog/projects.json');
const products = read('catalog/products.json').products;
const lifecycle = read('workflows/product-lifecycle.json');

function validateCatalog(value, productList = products) {
  if (!value || value.schema_version !== 1 || !Array.isArray(value.projects)) {
    throw new Error('Unsupported catalog schema');
  }
  if (value.entry_count !== value.projects.length) throw new Error('Catalog count mismatch');
  const known = new Set(productList.map(p => p.id));
  const ids = new Set();
  for (const item of value.projects) {
    if (typeof item.id !== 'string' || !/^[A-Z]+-\d+$/.test(item.id)) throw new Error('Invalid project ID');
    if (ids.has(item.id)) throw new Error('Duplicate project ID: ' + item.id);
    ids.add(item.id);
    if (typeof item.name !== 'string' || !item.name.trim()) throw new Error('Missing project name');
    if (!known.has(item.product_id)) throw new Error('Unknown product: ' + item.product_id);
    if (!['catalog_only', 'source_imported'].includes(item.implementation_status)) throw new Error('Invalid implementation status');
    if (typeof item.scope !== 'string' || !item.scope.trim()) throw new Error('Missing project scope');
    if (!item.evidence || typeof item.evidence.runtime_verified !== 'boolean') throw new Error('Missing runtime evidence status');
    if (item.implementation_status === 'source_imported' && (!item.source_path || !item.source_path.startsWith('mvps/'))) throw new Error('Missing imported source path');
  }
  return true;
}
validateCatalog(catalog);

function listProjects({ product, q = '', limit = 50, offset = 0 } = {}) {
  if (typeof q !== 'string' || q.length > 200) throw new RangeError('q must be text of at most 200 characters');
  if (product !== undefined && !products.some(p => p.id === product)) throw new RangeError('Unknown product');
  if (!Number.isInteger(limit) || limit < 1 || limit > 200) throw new RangeError('limit must be between 1 and 200');
  if (!Number.isInteger(offset) || offset < 0 || offset > 100000) throw new RangeError('offset must be between 0 and 100000');
  const query = q.toLowerCase();
  const matches = catalog.projects.filter(p => (!product || p.product_id === product) &&
    [p.id, p.name, p.scope].join(' ').toLowerCase().includes(query));
  return { total: matches.length, offset, limit, items: structuredClone(matches.slice(offset, offset + limit)) };
}
function getProject(id) { return structuredClone(catalog.projects.find(p => p.id === id) || null); }
function listProducts() {
  return products.map(p => ({ ...structuredClone(p), project_count: catalog.projects.filter(item => item.product_id === p.id).length }));
}
function listWorkflows() { return structuredClone(lifecycle); }
function canTransition(from, to, evidence) {
  if (!Object.prototype.hasOwnProperty.call(lifecycle.transitions, from) || !lifecycle.transitions[from].includes(to)) return false;
  if (['verified', 'release_candidate', 'released'].includes(to)) {
    const fields = ['source_hash', 'command', 'environment', 'result'];
    if (!evidence || !fields.every(key => typeof evidence[key] === 'string' && evidence[key].trim())) return false;
    if (evidence.result !== 'PASS' || !/^[a-f0-9]{64}$/.test(evidence.source_hash)) return false;
    if (to === 'released') {
      try {
        const url = new URL(evidence.remote_url);
        if (url.protocol !== 'https:' || !url.hostname || url.username || url.password) return false;
      } catch { return false; }
    }
  }
  return true;
}
module.exports = { validateCatalog, listProjects, getProject, listProducts, listWorkflows, canTransition };
