# Configuration

`config/workspace.example.json` is a declarative demo profile; it does not activate integrations. `nox.json` retains the legacy module declaration. Only the network HOST/PORT environment variables are consumed by the current API launcher. Other settings describe future integration contracts and are not claimed as enforced runtime controls.

Copy `.env.example` to a local environment file if needed. The application does not automatically load dotenv files; export variables in your shell or process manager. Default bind: loopback, port 3000. No authentication is implemented; do not expose this API externally.

No device MAC, WAN address, tenant identifier, account email, token or workstation path belongs in tracked config. Use runtime environment variables or a local secret manager for future adapters. `providers` is empty, telemetry and remote execution are disabled in the example. No live account integration is implemented.
