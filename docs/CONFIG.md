# Configuration Overview

NoxSuite uses a `nox.json` file in the repository root to describe the
modules and plugins that should be active. This file will later help
automation tools like NoxWizard bootstrap the correct components.

```json
{
  "version": "0.1.0",
  "modules": ["noxcore", "noxpanel", "noxguard"],
  "plugins": {
    "echo": {
      "message": "configured echo"
    }
  },
  "secretsPath": "./secrets"
}
```

Additional keys may be added over time as new modules are introduced.

The `plugins` object maps plugin module names to configuration objects. Each key should
correspond to a built-in plugin under `packages/noxcore/src/plugins` or an external
module resolvable by Node. NoxCore loads only the plugins specified here, passing the
configuration object to a plugin's `register` function. The plugin may export
`register` either as a named export or as its default export. This allows explicit
control over which features are enabled and how they behave.
