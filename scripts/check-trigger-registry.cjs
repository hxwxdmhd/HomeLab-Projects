'use strict';
/* Standalone static contract check. No network, secrets, or runtime side effects. */
const fs = require('node:fs');
const path = require('node:path');
const f = path.resolve(__dirname, '../workflows/trigger-registry.v1.json');
const r = JSON.parse(fs.readFileSync(f, 'utf8'));
const fail = message => { throw new Error('trigger-registry: ' + message); };
if (r.schema_version !== 1 || r.id !== 'hls.trigger-registry') fail('schema mismatch');
if (r.active !== false || r.target_environment !== 'staging' || r.default_policy !== 'fail_closed') fail('unsafe default');
if (r.processing_rules?.authorization !== 'every_side_effect') fail('missing authorization gate');
if (r.processing_rules?.idempotency !== 'required') fail('missing idempotency');
if (r.processing_rules?.evidence !== 'required_before_completed') fail('missing evidence gate');
if (!Array.isArray(r.required_event_fields) || !['event_id','task_id','scope_id','correlation_id'].every(k => r.required_event_fields.includes(k))) fail('missing event identity fields');
if (!Array.isArray(r.triggers) || r.triggers.length < 12) fail('incomplete trigger catalog');
const ids = new Set();
for (const t of r.triggers) {
  if (!t.id || !t.event || !t.source || !t.action || !t.approval) fail('incomplete trigger');
  if (ids.has(t.id)) fail('duplicate trigger: ' + t.id);
  ids.add(t.id);
}
for (const critical of ['operator.revoked','dependency.resolved','security.policy_violation','run.failed','evidence.missing','task.completed']) if (!ids.has(critical)) fail('missing critical: ' + critical);
console.log('PASS: declarative HLS trigger registry contract (' + ids.size + ' triggers; runtime disabled)');
