# Configuration Overview

NoxSuite uses a `nox.json` file in the repository root to describe the
modules and plugins that should be active. This file will later help
automation tools like NoxWizard bootstrap the correct components.

```json
{
  "version": "0.1.0",
  "modules": ["noxcore", "noxpanel", "noxguard"],
  "plugins": ["echo"],
  "secretsPath": "./secrets"
}
```

Additional keys may be added over time as new modules are introduced.

The `plugins` array lists plugin module names located in `packages/noxcore/src/plugins`.
NoxCore loads only the plugins specified in this list, allowing explicit control over
which features are enabled.
