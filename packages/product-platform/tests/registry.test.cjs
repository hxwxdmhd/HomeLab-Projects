const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const registry = require('../index.cjs');
const raw = () => JSON.parse(fs.readFileSync(path.join(__dirname, '../../../catalog/projects.json'), 'utf8'));

test('all catalog entries belong to one product and pagination preserves IDs', () => {
  const products = registry.listProducts();
  const all = registry.listProjects({ limit: 200 });
  assert.equal(products.length, 5);
  assert.equal(products.reduce((sum, p) => sum + p.project_count, 0), all.total);
  const first = registry.listProjects({ limit: 20 });
  const second = registry.listProjects({ limit: 20, offset: 20 });
  assert.equal(new Set([...first.items, ...second.items].map(p => p.id)).size, 40);
});
test('search and product filters are combined', () => {
  const result = registry.listProjects({ product: 'operations', q: 'compose-guardian' });
  assert.equal(result.total, 1);
  assert.equal(result.items[0].id, 'ADM-02');
  assert.equal(registry.listProjects({ product: 'learning', q: 'compose-guardian' }).total, 0);
});
test('queries reject invalid products and unbounded pagination', () => {
  for (const query of [{ product: 'missing' }, { limit: 0 }, { limit: 201 }, { limit: 1.5 }, { offset: -1 }, { q: [] }]) {
    assert.throws(() => registry.listProjects(query), RangeError);
  }
});
test('returned records cannot mutate the shared registry', () => {
  const record = registry.getProject('ADM-02');
  record.evidence.runtime_verified = true;
  assert.equal(registry.getProject('ADM-02').evidence.runtime_verified, false);
  assert.equal(registry.getProject('missing'), null);
});
test('validation rejects duplicate IDs, broken counts and unknown products', () => {
  const duplicate = raw(); duplicate.projects[1].id = duplicate.projects[0].id;
  assert.throws(() => registry.validateCatalog(duplicate), /Duplicate/);
  const count = raw(); count.entry_count++;
  assert.throws(() => registry.validateCatalog(count), /count mismatch/);
  const product = raw(); product.projects[0].product_id = 'unknown';
  assert.throws(() => registry.validateCatalog(product), /Unknown product/);
});
test('lifecycle does not promote unverified or failed evidence', () => {
  assert.equal(registry.canTransition('catalog_only', 'released'), false);
  assert.equal(registry.canTransition('source_imported', 'verified'), false);
  const evidence = { source_hash: 'a'.repeat(64), command: 'test-command', environment: 'isolated-fixture', result: 'FAIL' };
  assert.equal(registry.canTransition('source_imported', 'verified', evidence), false);
  evidence.result = 'PASS';
  assert.equal(registry.canTransition('source_imported', 'verified', { ...evidence, source_hash: 'fake' }), false);
  assert.equal(registry.canTransition('source_imported', 'verified', evidence), true);
  assert.equal(registry.canTransition('release_candidate', 'released', evidence), false);
  assert.equal(registry.canTransition('release_candidate', 'released', { ...evidence, remote_url: 'https://' }), false);
  assert.equal(registry.canTransition('release_candidate', 'released', { ...evidence, remote_url: 'https://example.invalid/releases/demo' }), true);
});
