# Threat Model

## Protected assets

- Administrative credentials and tokens
- Personal data and internal host information
- Integrity of collected evidence and generated reports
- Availability of the host being inspected

## Primary threats

- Malicious or malformed input files
- Path traversal and archive extraction attacks
- Secret leakage through reports or logs
- Unintended system modification
- Command injection through configuration values
- Misleading findings caused by incomplete evidence

## Controls

- Read-only or dry-run defaults
- Explicit input schemas and bounded file reads
- No shell interpolation of untrusted values
- Atomic output writes where practical
- Structured provenance and uncertainty fields
- Synthetic examples only
- Tests for dangerous edge cases

## Out of scope

The project is not an endpoint detection platform, authorization system, or substitute for a professional incident-response process. Findings are decision support and require operator review.
