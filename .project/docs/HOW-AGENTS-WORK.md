# How the agents work

Aria leads a fleet of 29 specialist agents. Each one owns a single clear area, is
defined by a markdown file in `.cursor/agents/<slug>.md`, runs as its own session,
and follows the same lifecycle and contract. Users never address them directly —
**Aria summons them** (rule 11 / rule 20).

## Anatomy of an agent

Each agent file has YAML frontmatter and a body:

```yaml
---
name: backend-lead          # the handle / id (must equal the filename)
description: …              # one-line role (used by runtimes for selection)
model: inherit             # the runtime/orchestrator assigns the real model
readonly: false            # false = write-capable; true = analysis only
display_name: "Forge — Backend Lead Engineer"
---
```

The body states the agent's **mission, responsibilities, required deliverables,
constraints, and completion contract**. `model: inherit` is deliberate — the
*actual* model is chosen per runtime by Aria for the cheapest capable fit
(see [How Aria works](HOW-ARIA-WORKS.md)).

## Read-only vs write-capable

- **Read-only** agents (architects, QA, security, orchestrator, product, SEO/research)
  produce plans, reviews, contracts, and evidence. They never touch production code.
- **Write-capable** agents (frontend, backend, platform, DB, infra, docs, elite
  design) implement — each in its **own git worktree**, never on the default branch.

This separation is what lets the fleet move fast without agents colliding, and it
enforces that **no agent reviews or approves its own work**.

## The lifecycle every agent follows

```
warm-start → scope-lock → work (checkpoints + heartbeats + control-signal checks)
           → completion report → ready signal → handoff
```

1. **Warm-start** (`scripts/warm_start_agent.sh`, run by the launcher): generates
   the agent's *context brief*, *impact radius*, scope-lock dir, control-signal
   file, and the exact opening prompt. Agents never cold-start.
2. **Scope lock**: the agent declares the files it will touch
   (`.project/tasks/<TASK>/scope-locks/<agent>.lock`) and stays inside it.
3. **Work with resilience** (rule 17): write a checkpoint every ~50–80 lines, a
   heartbeat so Aria knows it's alive, and re-check the control signal at each
   checkpoint (Aria may message, redirect, pause, or stop it).
4. **Completion report** (contract in `AGENTS.md`): status, files changed, tests
   run, acceptance results, security/data impact, rollback, evidence, next owner.
5. **Ready signal**: `.project/tasks/<TASK>/signals/<agent>.ready` tells the
   pipeline this stage is done; `run_next_agents.sh` then starts whatever is
   unblocked.

## How agents collaborate (rule 18)

There is no shared chat — collaboration is file-based and split in two tiers:

- **What to build** (scope, assignment, contracts, conflicts) → always through **Aria**.
- **How to build it** (a technical/design detail of already-assigned work) → a
  direct **peer consultation** file, recorded so the decision is auditable.

Anti-patterns are banned: invisible decisions, scope creep via a peer, approval by
consultation (QA/security are independent), and round-robin delegation.

## How agents get rights and capabilities

- An agent that needs a right it doesn't have (a tool, a path outside its lock, a
  destructive/production action) files `scripts/request_permission.sh`; **Aria
  decides** (`scripts/aria_permissions.py`). Default is deny.

```mermaid
sequenceDiagram
  participant Ag as Agent
  participant Ar as Aria
  Ag->>Ar: request_permission.sh — right + reason
  Note over Ar: default DENY
  Ar-->>Ag: grant or deny (written to permission ledger)
  Ag->>Ag: proceed only if status = granted
```

- If the *fleet* lacks a needed capability, it is **created**, not faked: a new
  agent (`new_agent.py`), skill (`new_skill.py`), or tool (`add_tool.py`) — only
  by Aria or an agent she has authorised.

## The roster at a glance

| Group | Agents |
|---|---|
| Orchestration & strategy | Aria (orchestrator), Vera (product director), Sage (human liaison), Mnemo (memory keeper) |
| Architecture | Atlas (solution), Cipher (identity/RBAC), Nexus (data), Canvas (UX) |
| Implementation | Nova (frontend lead), Lumis (elite frontend), Apex (homepage), Pixel (frontend worker), Forge (backend), Bedrock (platform), Shift (DB migration), Bridge (integration), Anchor (infra/SRE), Blaze (performance) |
| Quality | Scout (QA lead), Rover (browser exploration), Prism (RBAC persona), Lens (visual/a11y) |
| Release & security | Shield (security review), Helm (release) |
| Growth & docs | Beacon (SEO), Trace (technical SEO), Quill (content), Pulse (market research), Signal (AI visibility), Scribe (documentation) |

Full table with model tiers and read/write: [`AGENTS.md`](../../AGENTS.md) ·
team shape: [TEAM-TOPOLOGY.md](TEAM-TOPOLOGY.md).

## Adding your own agent

When your project needs a specialist that doesn't exist:

```bash
python3 scripts/new_agent.py data-pipeline-engineer --name Flux \
  --model gpt_backend --role "Owns streaming/ETL pipeline implementation" --write
```

This scaffolds the agent from `.project/templates/agent.md` and registers it in
`model-routing.yaml`, so Aria immediately knows it exists and can assign it.
