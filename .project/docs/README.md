# Aria's Agent Fleet — documentation

Start here, then go deep.

## Core
- [How Aria thinks and works](HOW-ARIA-WORKS.md) — the orchestrator's mental model, the loop she runs, model economy, governance, control plane, escalation.
- [How the agents work](HOW-AGENTS-WORK.md) — agent anatomy, read vs write, the lifecycle, collaboration, the roster, adding your own.
- [What Aria's Fleet can do](WHAT-ARIAS-FLEET-CAN-DO.md) — what to ask `@aria`, what it's good at, what you get back, why it saves time/money.
- [What goes to which model and why](MODEL-ROUTING.md) — the tier→model map (Haiku vs Opus), and lite triage for the orchestrator.

## Reference
- [`../../README.md`](../../README.md) — overview, runtimes, shortcuts, scripts, rules, configuration.
- [`../../AGENTS.md`](../../AGENTS.md) — the constitution: `@aria` entry point, non-negotiable rules, roster, completion contract, escalation.
- [`../../INSTALL.md`](../../INSTALL.md) — install & first run.

## Operating model
- [ORCHESTRATION.md](ORCHESTRATION.md) — orchestration specifics.
- [TEAM-TOPOLOGY.md](TEAM-TOPOLOGY.md) — team shape and squad principle.
- [MODEL-EXECUTION.md](MODEL-EXECUTION.md) — model execution policy.
- [QA-STRATEGY.md](QA-STRATEGY.md) · [SECURITY.md](SECURITY.md) · [SEO.md](SEO.md) — quality, security, and public-web gates.

## Rules (always-on, in `.cursor/rules/`)
The governance that binds every agent — notably rule 17 (resilience), 18
(collaboration), 19 (control plane), 20 (fleet governance), 21 (runtime & model
economy). See `.cursor/rules/`.
