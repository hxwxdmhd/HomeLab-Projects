# Security Policy

## Supported versions

Only the latest tagged release and the default branch receive security fixes.

## Reporting a vulnerability

Do not open a public issue containing credentials, personal data, exploit payloads, or sensitive infrastructure details. Use GitHub private vulnerability reporting when enabled, or contact the repository owner through a private channel.

## Security boundary

The tool is designed to fail closed, avoid collecting secrets, and default to read-only or dry-run behavior. Generated reports may still contain operational metadata. Review reports before sharing them outside the target environment.
