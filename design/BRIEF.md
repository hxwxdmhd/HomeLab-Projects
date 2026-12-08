# HLS Workspace design brief

Target: a responsive desktop-first workspace that also works on Android. User: one operator managing multiple projects, agents, models, providers and devices. Primary outcome: choose the next useful task, understand resource pressure and inspect its evidence before acting.

Structure: one shared shell and five product areas. The first screen focuses on a project/work queue with evidence and a next-action panel. A second-level operations view may show agent roles, worker leases, device capabilities, model/provider capability metadata, CPU/RAM/GPU telemetry and approvals. Do not turn the interface into a wall of module cards.

Separate catalog status from live service health; simulated agents from real processes; model/provider capability from account identity; telemetry from durable evidence. Never show credentials, session state, private endpoints or raw personal data.

Defaults: calm dark surfaces, readable 14–16 px body type, restrained violet accent, no decorative gradients or unnecessary motion. Provide a light theme, visible focus, keyboard navigation, accessible status text and a narrow-screen list layout. Settings use neutral demo values only.

Three directions remain available: operations workbench, product launch workspace and task-first focus view. Visual selection is pending. Do not claim mockup controls execute live integrations.