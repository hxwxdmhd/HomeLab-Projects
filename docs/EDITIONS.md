# Product and licensing boundaries

The public repository is an independently useful open-source core, not a mirror of a private operational environment.

| Tier | Scope |
|---|---|
| Open-source core | Local diagnostics, registry, schemas, portable evidence, local CLI tools, synthetic examples, basic workflows |
| Optional commercial extensions | Separately developed team administration, organizational policy, managed deployments, support, audit exports and licensed integrations, subject to product and license review |
| Private operations | Business-specific orchestration, customer and account integrations, internal model routing, deployment manifests, private evaluation data and operational evidence; never published |

Commercial candidates are proposals, not existing products or pricing commitments. The public core must work without a paid account. Do not remove existing open-source capabilities simply to create a paywall.

## Technical separation

Use versioned, documented interfaces and independently deployable services. Treat public core code as an external dependency, not as code automatically available for proprietary relicensing. Keep public and private repository histories separate; do not add private remotes or configuration to public source.

## License gate

The public root currently uses GPL-3.0; imported components retain their own licenses. A separate repository or API does not automatically settle whether a combined distribution is subject to copyleft. Before distributing proprietary extensions, review copyright ownership, third-party notices, dependency licenses and the actual integration/distribution model. No license change is made here.

## Publication gate

Every transfer requires a source inventory, ownership/license review, explicit public scope, secret and privacy review, synthetic tests and a commit-specific verification record. Never commit secrets, account sessions, customer data, or live private infrastructure state even in a private repository.
