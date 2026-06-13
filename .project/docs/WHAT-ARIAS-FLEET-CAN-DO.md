# What Aria's Agent Fleet can do for you

You bring a goal; Aria turns it into a planned, reviewed, evidenced result. You
only ever talk to **`@aria`** — she assembles the right specialists, picks the
cheapest capable models for your runtime, brokers permissions, and drives the work
to a release-ready state.

## How you use it

In any runtime, just address Aria:

```text
@aria add permission-aware saved filters to the boards module
@aria our checkout p95 latency regressed this week — find and fix it
@aria audit and improve SEO + accessibility on the public pricing page
@aria design and ship a homepage that explains the product to enterprise buyers
@aria a CVE was reported in our auth dependency — triage and remediate safely
```

Aria triages, plans, and runs the fleet. You review decisions she surfaces and
approve the few that need a human. (`@aria` is native in Cursor/Claude Code and an
instructed convention in Codex/Kimi — see [`AGENTS.md`](../../AGENTS.md).)

## What it's good at

- **Ship a feature end-to-end** — product spec → architecture & RBAC → backend +
  frontend + migration (in isolated worktrees) → QA (functional, permission, visual)
  → independent security review → docs → release checklist. No agent approves its
  own work; every gate needs evidence.
- **Fix production issues** — Aria reads the code graph for the impact radius,
  scopes the change, routes it to the right engineer, and gates it through QA and
  security before release.
- **Harden security & access control** — Cipher designs authorization; Prism tests
  every persona/permission boundary; Shield runs an independent threat review.
- **Migrate data safely** — Shift uses expand-migrate-contract with forward
  validation, rollback, and volume-test evidence.
- **Grow the public surface** — Apex/Lumis design and build; Beacon/Trace handle
  SEO; Lens checks accessibility; Pulse/Signal handle market and AI-search visibility.
- **Keep itself sharp** — Mnemo maintains a knowledge graph so agents start with
  context instead of re-reading the repo; the pipeline can run autonomously from
  events (CI failures, CVEs, latency breaches).

## What you get back

For every task, under `.project/tasks/<TASK-ID>/`: a triage, an impact radius, an
orchestration plan with a gate table, per-agent completion reports with evidence, a
security review where relevant, a release checklist, and a recorded model/cost plan.

## Why it saves you money and time

- **Cheapest capable model per role** on whatever runtime you use — flagships only
  where the work demands it; small models for the rest. See the plan before you
  spend: `python3 scripts/plan_models.py`.
- **Cost ledger** — run with `PROJECT_RECORD_COST=true` and actual spend is recorded
  per task; review with `./fleet cost <TASK>`.
- **Minimal squads + token discipline** baked into the rules, so you're not paying
  for redundant agents or wasted reasoning.

## Runs wherever you work

Cursor, Claude Code, Codex, Kimi, or by hand — the same fleet, same rules, same
agents. Aria detects the runtime and adapts. Set it up once per runtime with
`scripts/sync_runtime.sh <runtime>`. See the runtime table in [`../../README.md`](../../README.md).

## Make it yours

The fleet is project-agnostic. Describe your project in `AGENTS.md` (Mission) and
`.project/knowledge/`, list your product areas in
`.project/config/product-map.yaml`, and add any specialists you need with
`new_agent.py` / `new_skill.py` / `add_tool.py`. Verify everything any time with
`bash scripts/e2e_test.sh`.

## Common commands

```bash
./fleet status                       # what the fleet is right now
./fleet orchestrate TASK-1001 "…"    # hand Aria a task from the terminal
./fleet plan --runtime claude-code   # model + cost plan
./fleet next TASK-1001               # advance the pipeline
./fleet cost TASK-1001               # recorded spend
./fleet test                         # end-to-end self-test
```

More: [How Aria works](HOW-ARIA-WORKS.md) · [How the agents work](HOW-AGENTS-WORK.md)
