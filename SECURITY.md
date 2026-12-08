# Security Policy

## Scope and security posture

HomeLab Projects is a public source workspace containing a project registry, a local development API and independently packaged tools. It is not a production deployment or a remotely managed homelab control plane.

The NoxCore API currently has no authentication and is intended for loopback-only local development. Do not expose it to a LAN, VPN, reverse proxy or public network.

## Public repository boundary

Do not commit or attach any of the following:

- API keys, passwords, bearer tokens, OAuth credentials, refresh tokens, cookies or session material
- Browser profiles, local storage, HAR files, authentication databases or account exports
- Personal provider/subscription bridges, private account-routing proxies or session-backed model adapters
- Browser-session relays, private model endpoints and account-specific provider configuration
- Internal hostnames, VPN/tailnet identifiers, private IP maps, machine-specific paths or service endpoints
- Private task traces, chat exports, personal documents, customer data, backups or database snapshots
- Project names, scopes, backlog titles or roadmap text that disclose private or unreleased work
- Production configuration or logs that reveal identities, infrastructure topology or access patterns

Use synthetic fixtures, reserved example domains, neutral paths and non-working placeholders. A file being ignored by Git does not make it safe to paste into an issue, pull request or chat.

## Safe defaults

- Keep example configurations local-first and disabled for live integrations.
- Keep secrets outside the repository and load them from an approved local secret manager or environment.
- Do not add remote execution, account synchronization or provider integrations without a reviewed threat model and explicit authorization.
- Preserve source licenses and provenance when importing code.
- Treat catalog status and historical test results as distinct from live runtime verification.

## Reporting a vulnerability

Do not publish credentials, exploit details or sensitive infrastructure data in a public issue. If GitHub private vulnerability reporting is enabled for this repository, use it. Otherwise, contact the maintainer through a verified private channel and provide only the minimum information needed to reproduce the issue.

## If sensitive material is committed

Revoke or rotate exposed credentials first. Removing a file in a later commit does not erase it from Git history or revoke a credential. History cleanup and branch/ref changes require a separate reviewed remediation plan.

## Private and commercial extensions

Private source repositories are not secret stores. Keep production credentials, session material, customer data and actual deployment state out of Git regardless of visibility. Review license compatibility before sharing code across the public core and separately distributed extensions.
