# Configuration

config/workspace.example.json is a declarative demo profile. It does not activate integrations or enforce the control-plane contracts. Only HOST and PORT are consumed by the current API launcher.

Copy .env.example to a local environment file if needed. The application does not automatically load dotenv files; export variables in your shell or process manager. Default bind: loopback, port 3000. No authentication is implemented; do not expose this API externally.

The example profile keeps providers empty, live integrations disabled, remote execution disabled and write actions disabled. The proposed orchestration section records a ten-worker ceiling, heartbeat/lease defaults and a dry-run execution mode; these are design defaults, not active runtime controls.

No device MAC, WAN address, tenant identifier, account email, token, browser session, provider subscription state, private endpoint or workstation path belongs in tracked config. Use runtime environment variables or a local secret manager for future adapters. Never commit actual credentials or session material.

Docker and WSL2 are optional execution backends. Native local operation must remain possible without Docker, WSL2 or internet access.