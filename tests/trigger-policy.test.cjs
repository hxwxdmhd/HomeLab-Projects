'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { spawnSync } = require('node:child_process');
const path = require('node:path');
const { validateRegistry, retryDecision, selectProfile } = require('../scripts/lib/trigger-policy.cjs');
const registry = JSON.parse(readFileSync(path.join(__dirname, '../workflows/trigger-registry.v1.json')));
const policy = { maxAttempts: 3, baseDelayMs: 1000, maxDelayMs: 10000 };
const now = 100000;
const safe = () => ({ attempts: 1, authorized: true, revoked: false,
  grantExpiresAt: now + 60000, destructive: false, circuitOpen: false,
  failureClass: 'transient', idempotent: true, priorOutcomeKnown: true,
  dependenciesReady: true, resourcesReady: true, budgetAvailable: true });
const skill = capability => ({ capability, id: capability, version: 'test-v1',
  enabled: true, approved: true, sha256: 'a'.repeat(64), loadedSha256: 'a'.repeat(64) });

test('current manifest is accepted by both API and CLI', () => {
  assert.equal(validateRegistry(structuredClone(registry)).triggers.length, 20);
  const run = spawnSync(process.execPath, [path.join(__dirname, '../scripts/check-trigger-registry.cjs')]);
  assert.equal(run.status, 0, String(run.stderr));
});
for (const [name, mutate] of [
  ['activation', r => r.active = true],
  ['production', r => r.target_environment = 'production'],
  ['negative retries', r => r.processing_rules.max_run_attempts = -1],
  ['string retries', r => r.processing_rules.max_run_attempts = '3'],
  ['excess retries', r => r.processing_rules.max_run_attempts = 4],
  ['revocation disabled', r => r.processing_rules.emergency_stop = 'ignore'],
  ['security weakened', r => r.processing_rules.security_boundary = 'client'],
  ['missing causation', r => r.required_event_fields = r.required_event_fields.filter(x => x !== 'causation_id')],
  ['duplicate field', r => r.required_event_fields[0] = r.required_event_fields[1]],
  ['object action', r => r.triggers[0].action = {}],
  ['blank source', r => r.triggers[0].source = ' '],
  ['duplicate trigger', r => r.triggers.push(r.triggers[0])],
  ['missing operator approval', r => r.triggers = r.triggers.filter(x => x.id !== 'operator.approved')],
  ['critical approval bypass', r => r.triggers.find(x => x.id === 'operator.approved').approval = 'none'],
  ['critical action bypass', r => r.triggers.find(x => x.id === 'operator.revoked').action = 'continue'],
  ['unknown approval mode', r => r.triggers[0].approval = 'always']
]) test('registry rejects ' + name, () => {
  const r = structuredClone(registry); mutate(r);
  assert.throws(() => validateRegistry(r), /trigger-policy/);
});

test('retry loop terminates after three total attempts, preserving history', () => {
  let state = safe(), time = now;
  const history = [];
  for (let i = 0; i < 10; i++) {
    const result = retryDecision(state, policy, time); history.push(result);
    if (result.decision !== 'RETRY') break;
    state = { ...state, attempts: result.nextAttempt }; time = result.notBeforeMs;
  }
  assert.deepEqual(history.map(x => x.decision), ['RETRY', 'RETRY', 'STOP']);
  assert.equal(history[0].notBeforeMs, now + 1000);
  assert.equal(history[1].notBeforeMs, now + 3000);
  assert.equal(history[2].reason, 'attempts_exhausted');
});
for (const [name, patch, expected] of [
  ['revoked scope', { revoked: true }, 'STOP'],
  ['missing scope', { authorized: undefined }, 'STOP'],
  ['expired scope', { grantExpiresAt: now }, 'STOP'],
  ['expires during backoff', { grantExpiresAt: now + 500 }, 'STOP'],
  ['destructive write', { destructive: true }, 'STOP'],
  ['unknown effect', { priorOutcomeKnown: false }, 'STOP'],
  ['non-idempotent action', { idempotent: false }, 'STOP'],
  ['permanent failure', { failureClass: 'permanent' }, 'STOP'],
  ['test assertion failure', { failureClass: 'assertion' }, 'STOP'],
  ['auth failure', { failureClass: 'authorization' }, 'STOP'],
  ['budget exhausted', { budgetAvailable: false }, 'STOP'],
  ['circuit open', { circuitOpen: true }, 'WAIT'],
  ['host offline', { resourcesReady: false }, 'WAIT'],
  ['missing dependency', { dependenciesReady: false }, 'WAIT'],
  ['long Retry-After', { retryAfterMs: 20000 }, 'WAIT'],
  ['negative Retry-After', { retryAfterMs: -1 }, 'STOP']
]) test('retry: ' + name, () => {
  assert.equal(retryDecision({ ...safe(), ...patch }, policy, now).decision, expected);
});
test('revalidates revocation after scheduling and honors Retry-After', () => {
  const state = { ...safe(), retryAfterMs: 5000 };
  const first = retryDecision(state, policy, now);
  assert.equal(first.notBeforeMs, now + 5000);
  assert.equal(first.revalidateBeforeDispatch, true);
  assert.equal(retryDecision({ ...state, revoked: true }, policy, first.notBeforeMs).decision, 'STOP');
});
test('malformed retry policies and counters fail closed', () => {
  for (const bad of [0, -1, 4, Infinity, '3', 1.5]) {
    assert.throws(() => retryDecision(safe(), { ...policy, maxAttempts: bad }, now));
  }
  assert.throws(() => retryDecision({ ...safe(), attempts: 0 }, policy, now));
  assert.throws(() => retryDecision(safe(), { ...policy, maxDelayMs: 0 }, now));
});
test('selects reviewer only from one approved, loaded skill', () => {
  const selected = selectProfile('review', [skill('code-review')], {});
  assert.equal(selected.role, 'reviewer'); assert.equal(selected.mode, 'read_only');
  assert.equal(selected.skills[0].sha256, 'a'.repeat(64));
});
for (const [name, inventory] of [
  ['missing', []],
  ['disabled', [{ ...skill('code-review'), enabled: false }]],
  ['unapproved', [{ ...skill('code-review'), approved: false }]],
  ['not loaded', [{ ...skill('code-review'), loadedSha256: undefined }]],
  ['hash mismatch', [{ ...skill('code-review'), loadedSha256: 'b'.repeat(64) }]],
  ['ambiguous', [skill('code-review'), { ...skill('code-review'), id: 'alternative' }]]
]) test('skill selection blocks ' + name, () => {
  assert.equal(selectProfile('review', inventory, {}).decision, 'BLOCKED');
});
test('repair needs existing write authorization and all capabilities', () => {
  const inventory = [skill('code-review'), skill('scoped-repair')];
  assert.equal(selectProfile('repair', inventory, {}).decision, 'BLOCKED');
  assert.equal(selectProfile('repair', inventory.slice(0, 1), { writeAuthorized: true }).decision, 'BLOCKED');
  assert.equal(selectProfile('repair', inventory, { writeAuthorized: true }).role, 'implementer');
});
test('independent verification requires distinct authenticated identities', () => {
  const inventory = [skill('evidence-verification')];
  for (const context of [{}, { actorId: 'one', implementerId: 'one' }]) {
    assert.equal(selectProfile('verify', inventory, context).decision, 'BLOCKED');
  }
  assert.equal(selectProfile('verify', inventory, { actorId: 'two', implementerId: 'one' }).role, 'verifier');
});
test('unknown phases, including inherited properties, cannot select roles', () => {
  for (const phase of ['deploy', '__proto__', 'constructor']) {
    assert.throws(() => selectProfile(phase, [], {}), /unknown phase/);
  }
});
test('recovery selects observer with a verified diagnostic skill', () => {
  assert.equal(selectProfile('recovery', [skill('recovery-diagnostics')], {}).role, 'observer');
});
