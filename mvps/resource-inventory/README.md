# Resource Inventory

Read-only local process-family counts and resident-memory totals. This small, independently written core module implements the aggregate-inventory design; it does not contain a private host collector or host-specific configuration.

Install: python -m pip install .
Run: resource-inventory

Only recognized runtime families appear in JSON output. No hostnames, process IDs, arbitrary process names, command lines, environment, paths, network listeners, credentials, SSH or outbound traffic. A missing process name, failed enumeration or count limit returns a PARTIAL report with unknown families rather than misleading complete totals. Unavailable memory samples are counted separately. RSS totals are summed observations, not unique physical RAM. No process control or automatic optimization.

Exit 0 = OK; exit 1 = PARTIAL. The operator controls report retention and sharing. Even aggregate workload counts can be private.

CPU/GPU/VRAM, process-tree identity, service ownership, container/WSL grouping and optimization recommendations remain planned. This is not a full supervisor.

License: GPL-3.0-only under the repository root license.
