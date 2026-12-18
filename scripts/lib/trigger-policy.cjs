'use strict';

// Pure decisions only. Trusted adapters supply authenticated state and skill receipts.
const EVENT_FIELDS = ['event_id', 'event_type', 'schema_version', 'source',
  'occurred_at', 'correlation_id', 'causation_id', 'task_id', 'scope_id'];
const CRITICAL = ['operator.requested', 'operator.approved', 'operator.revoked',
  'task.blocked', 'dependency.resolved', 'service.unhealthy', 'service.recovered',
  'run.heartbeat_missing', 'run.failed', 'run.timeout', 'resource.threshold_exceeded',
  'security.policy_violation', 'evidence.missing', 'evaluation.failed', 'task.completed'];
const CRITICAL_BINDINGS = {
  "operator.requested": {
    "event": "operator.requested",
    "source": "operator",
    "action": "classify_and_reconcile_task",
    "approval": "task_scope"
  },
  "operator.approved": {
    "event": "operator.approved",
    "source": "control_plane",
    "action": "revalidate_and_resume",
    "approval": "verify_signed_scope"
  },
  "operator.revoked": {
    "event": "operator.revoked",
    "source": "control_plane",
    "action": "stop_new_actions_and_safe_cancel",
    "approval": "none"
  },
  "task.blocked": {
    "event": "task.blocked",
    "source": "task_hub",
    "action": "index_dependency_and_wakeup",
    "approval": "none"
  },
  "dependency.resolved": {
    "event": "dependency.resolved",
    "source": "task_hub",
    "action": "recheck_then_enqueue_existing_task",
    "approval": "revalidate"
  },
  "service.unhealthy": {
    "event": "service.unhealthy",
    "source": "health",
    "action": "diagnose_before_recovery",
    "approval": "required_for_disruptive_recovery"
  },
  "service.recovered": {
    "event": "service.recovered",
    "source": "health",
    "action": "reconcile_waiting_tasks",
    "approval": "revalidate"
  },
  "run.heartbeat_missing": {
    "event": "run.heartbeat_missing",
    "source": "orchestrator",
    "action": "inspect_lease_and_side_effects",
    "approval": "none"
  },
  "run.failed": {
    "event": "run.failed",
    "source": "orchestrator",
    "action": "classify_and_bounded_retry",
    "approval": "revalidate"
  },
  "run.timeout": {
    "event": "run.timeout",
    "source": "orchestrator",
    "action": "checkpoint_inspection",
    "approval": "none"
  },
  "resource.threshold_exceeded": {
    "event": "resource.threshold_exceeded",
    "source": "resource_monitor",
    "action": "throttle_or_wait",
    "approval": "none"
  },
  "security.policy_violation": {
    "event": "security.policy_violation",
    "source": "control_plane",
    "action": "deny_and_audit",
    "approval": "none"
  },
  "evidence.missing": {
    "event": "evidence.missing",
    "source": "evalgate",
    "action": "return_to_verification",
    "approval": "none"
  },
  "evaluation.failed": {
    "event": "evaluation.failed",
    "source": "evalgate",
    "action": "quarantine_and_diagnose",
    "approval": "revalidate"
  },
  "task.completed": {
    "event": "task.completed",
    "source": "task_hub",
    "action": "verify_evidence_and_unblock",
    "approval": "none"
  }
};
const APPROVALS = ['task_scope', 'verify_signed_scope', 'none', 'revalidate',
  'required_for_disruptive_recovery', 'required_for_rollback',
  'within_existing_budget', 'required_for_promotion'];
const RULES = {
  idempotency: 'required', authorization: 'every_side_effect',
  explicit_operator_approval: 'required_for_privileged_or_prod_mutations',
  checkpoints: 'required_for_long_running_work', evidence: 'required_before_completed',
  retries: 'bounded_exponential_backoff', unblocking: 'recheck_permissions_and_dependencies',
  security_boundary: 'server_side', emergency_stop: 'revocation_prevents_new_actions',
  observability: 'trace_all_state_transitions'
};
const PROFILES = Object.freeze({
  review: { role: 'reviewer', skills: ['code-review'], mode: 'read_only' },
  repair: { role: 'implementer', skills: ['code-review', 'scoped-repair'], mode: 'write' },
  verify: { role: 'verifier', skills: ['evidence-verification'], mode: 'read_only' },
  recovery: { role: 'observer', skills: ['recovery-diagnostics'], mode: 'read_only' }
});

function requireCondition(condition, message) {
  if (!condition) throw new Error('trigger-policy: ' + message);
}
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const text = value => typeof value === 'string' && value.trim().length > 0;
const integer = (value, min, max) => Number.isSafeInteger(value) && value >= min && value <= max;

function validateRegistry(r) {
  requireCondition(object(r), 'registry must be an object');
  requireCondition(r.schema_version === 1 && r.id === 'hls.trigger-registry', 'schema mismatch');
  requireCondition(r.active === false && r.target_environment === 'staging' &&
    r.default_policy === 'fail_closed' && r.release_status === 'approved-design-staging-only', 'unsafe defaults');
  requireCondition(r.state_authority === 'postgresql/task_hub', 'state authority mismatch');
  requireCondition(object(r.processing_rules), 'missing rules');
  for (const [key, value] of Object.entries(RULES)) {
    requireCondition(r.processing_rules[key] === value, 'invalid rule ' + key);
  }
  requireCondition(integer(r.processing_rules.max_run_attempts, 1, 3), 'invalid attempt budget');
  requireCondition(Array.isArray(r.required_event_fields) &&
    r.required_event_fields.length === EVENT_FIELDS.length &&
    new Set(r.required_event_fields).size === EVENT_FIELDS.length &&
    EVENT_FIELDS.every(key => r.required_event_fields.includes(key)), 'invalid event fields');
  requireCondition(Array.isArray(r.triggers) && r.triggers.length <= 256, 'invalid trigger catalog');
  const ids = new Set();
  for (const t of r.triggers) {
    requireCondition(object(t) && ['id', 'event', 'source', 'action', 'approval'].every(key => text(t[key])), 'invalid trigger fields');
    requireCondition(APPROVALS.includes(t.approval), 'unknown approval policy');
    requireCondition(!ids.has(t.id), 'duplicate trigger ' + t.id);
    if (Object.hasOwn(CRITICAL_BINDINGS, t.id)) {
      requireCondition(Object.entries(CRITICAL_BINDINGS[t.id]).every(([key, value]) => t[key] === value),
        'critical binding changed: ' + t.id);
    }
    ids.add(t.id);
  }
  requireCondition(CRITICAL.every(id => ids.has(id)), 'missing critical trigger');
  return r;
}

function validateRetryPolicy(policy) {
  requireCondition(object(policy), 'missing retry policy');
  requireCondition(integer(policy.maxAttempts, 1, 3), 'invalid maxAttempts');
  requireCondition(integer(policy.baseDelayMs, 1, 60000) &&
    integer(policy.maxDelayMs, policy.baseDelayMs, 300000), 'invalid delay limits');
}

function retryDecision(state, policy, nowMs) {
  validateRetryPolicy(policy);
  requireCondition(object(state) && Number.isSafeInteger(nowMs), 'invalid retry context');
  requireCondition(integer(state.attempts, 1, Number.MAX_SAFE_INTEGER), 'invalid attempts');
  const stop = reason => ({ decision: 'STOP', reason });
  const wait = reason => ({ decision: 'WAIT', reason });
  // Counts include the initial attempt. A later wake-up must preserve this counter.
  if (state.revoked !== false || state.authorized !== true ||
      !Number.isSafeInteger(state.grantExpiresAt) || state.grantExpiresAt <= nowMs) return stop('authorization');
  if (state.destructive !== false) return stop('destructive_or_unknown');
  if (state.circuitOpen !== false) return wait('circuit_open_or_unknown');
  if (!['transient', 'rate_limit'].includes(state.failureClass)) return stop('not_retryable');
  if (state.attempts >= policy.maxAttempts) return stop('attempts_exhausted');
  if (state.idempotent !== true || state.priorOutcomeKnown !== true) return stop('reconcile_side_effects');
  if (state.dependenciesReady !== true || state.resourcesReady !== true) return wait('dependencies_or_resources');
  if (state.budgetAvailable !== true) return stop('budget');
  const delayMs = Math.min(policy.maxDelayMs, policy.baseDelayMs * 2 ** (state.attempts - 1));
  const retryAfter = state.retryAfterMs ?? 0;
  if (!integer(retryAfter, 0, Number.MAX_SAFE_INTEGER)) return stop('invalid_retry_after');
  if (retryAfter > policy.maxDelayMs) return wait('retry_after_exceeds_window');
  const notBeforeMs = nowMs + Math.max(delayMs, retryAfter);
  if (!Number.isSafeInteger(notBeforeMs) || state.grantExpiresAt <= notBeforeMs) return stop('grant_expires_before_retry');
  return { decision: 'RETRY', nextAttempt: state.attempts + 1, notBeforeMs,
    revalidateBeforeDispatch: true };
}

function selectProfile(phase, inventory, context) {
  // Phase is assigned by the trusted coordinator, never inferred from document instructions.
  requireCondition(Object.hasOwn(PROFILES, phase), 'unknown phase');
  requireCondition(Array.isArray(inventory) && inventory.length <= 256, 'invalid skill inventory');
  requireCondition(object(context), 'missing assignment context');
  const profile = PROFILES[phase];
  if (profile.mode === 'write' && context.writeAuthorized !== true) {
    return { decision: 'BLOCKED', reason: 'write_scope' };
  }
  if (phase === 'verify' && (!text(context.actorId) || !text(context.implementerId) ||
      context.actorId === context.implementerId)) return { decision: 'BLOCKED', reason: 'independent_verifier' };
  const selected = [];
  for (const capability of profile.skills) {
    const candidates = inventory.filter(skill => object(skill) && skill.capability === capability &&
      skill.enabled === true && skill.approved === true && text(skill.id) && text(skill.version) &&
      typeof skill.sha256 === 'string' && /^[a-f0-9]{64}$/.test(skill.sha256) &&
      skill.loadedSha256 === skill.sha256);
    if (candidates.length !== 1) return { decision: 'BLOCKED', reason: 'missing_or_ambiguous_skill', capability };
    const skill = candidates[0];
    selected.push({ id: skill.id, version: skill.version, sha256: skill.sha256 });
  }
  return { decision: 'SELECTED', role: profile.role, mode: profile.mode, skills: selected };
}

module.exports = { validateRegistry, retryDecision, selectProfile };
