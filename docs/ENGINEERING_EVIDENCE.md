# Engineering execution and evidence standard

## One evidence envelope

All tools should emit a common, versioned record containing:

- Evidence ID, job ID, project ID and task ID
- Source commit and SHA-256 source/input/plan hashes
- Tool and runtime versions
- Environment class and platform (without private host identity)
- Declared command/check name, exit code and duration
- Result: PASS, FAIL, BLOCKED or INCONCLUSIVE
- Verification mode: synthetic, local, integration or production
- Artifact IDs, checksums and media types
- Redaction status and provenance references

Do not place raw credentials, cookies, account identifiers, absolute workstation paths or personal source data in the envelope. Artifact paths are local implementation details; publish opaque artifact IDs and hashes instead.

## Build and artifact verification

A reproducible build flow should separate:

1. Inventory and source hashing
2. Plan creation
3. Plan verification
4. Approved execution
5. Progress/checkpoint recording
6. Output verification
7. Report creation and provenance capture

A valid plan is not proof of execution. A successful build is not proof of runtime behavior. A report must identify the exact source commit and command that produced it.

## Regression gate requirements

- Positive and negative fixtures for each rule.
- Invalid or malformed candidate output must fail explicitly.
- Non-zero process exit codes must be preserved and evaluated.
- JSON and JUnit output must agree on pass/fail totals.
- Baseline tolerances must be explicit, versioned and non-zero only when justified; never silently ignore a regression.
- Run the same portable checks on Windows and Linux where both are supported.
- Record skipped tests and unavailable dependencies as NOT RUN, not PASS.

## Dataset and judgment provenance

For large evaluation corpora, retain stable pair IDs, source bindings, input hashes, dataset version, evaluator/model version, judgment version and checkpoint identity. A changed source binding invalidates the dependent judgment. Distinguish current judgments from historical revisions. Do not publish private datasets, raw conversations, screenshots, financial/health records or private corpus counts in this repository; use synthetic fixtures and aggregate, redacted metrics.

## Model and provider performance benchmarks

Every benchmark should record model artifact digest, quantization, runtime version, hardware class, device allocation, warm-up policy, sample count, prompt/output sizes, cache state, concurrency and measurement method. Report prefill and decode separately, along with median and tail latency, throughput, memory use and errors. A/B tests change one variable at a time and preserve the baseline. Anomalies require repeatable reproduction and an explanation before claiming an optimization.

## Release gate

A release candidate requires source/license review, clean dependency checks, passing tests, reproducible build evidence, security review, documented limitations and a rollback plan. Historical local success, a green lint run or a catalog status is not a release approval.