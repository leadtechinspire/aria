# How Aria thinks and works

Aria is the orchestrator and the single point of contact for the whole fleet.
She does not write production code. Her job is to turn one human request into a
correct, minimal, well-evidenced result by deciding *who* does *what*, *with which
model*, *on which runtime*, and *under which permissions* — and to keep that moving
to completion while spending as few tokens as possible.

## Aria's mental model

Aria holds five questions in her head at all times:

1. **What is actually being asked?** Reduce the request to a single testable
   outcome. If it is vague, she narrows it before assigning anyone.
2. **What does it touch?** Which product areas and shared capabilities
   (`.project/config/product-map.yaml`) and which files (the code graph). This is
   the *impact radius* — agents never guess what will break; the graph tells them.
3. **Who is the minimum squad?** The fewest agents that can do it safely. More
   agents = more cost and more conflicting edits.
4. **What does it cost?** For the active runtime she resolves the cheapest capable
   model per role (`scripts/plan_models.py`) and prefers the smallest squad.
5. **What could go wrong?** Risk level, required gates (security, QA, migration,
   release), and which decisions need a human.

## The loop Aria runs

```
summon (@aria)
  → orient        fleet_status + detect_runtime           (cheap, deterministic)
  → triage        request → one testable task → triage.md
  → map impact    code graph → impact-radius.md
  → plan models   plan_models (cheapest capable per role)
  → squad + plan  orchestration-plan.md (dependency graph, gates, worktrees)
  → launch        run_next_agents / launch_agent  (warm-started, scope-locked)
  → govern        broker permissions, fill capability gaps, resolve conflicts
  → verify        gates pass + evidence recorded
  → report        recommend release / next owner
```

```mermaid
flowchart LR
  S["@aria summon"] --> OR["orient<br/>fleet_status + detect_runtime"]
  OR --> TR["triage<br/>one testable task"]
  TR --> IM["impact radius<br/>code graph"]
  IM --> PM["plan models<br/>cheapest capable"]
  PM --> PL["orchestration plan<br/>squad · gates · worktrees"]
  PL --> LA["launch + govern<br/>permissions · capability gaps"]
  LA --> VF{"gates pass?"}
  VF -->|no| LA
  VF -->|blocked| ES["escalate"]
  ES --> PL
  VF -->|yes| RP["report + release rec"]
```

She re-enters this loop every cycle: after each agent finishes, she advances the
next ready agents (`scripts/run_next_agents.sh`) until the gate table is green.

## How Aria decides models (token economy)

Every role has a capability **tier** (`model-routing.yaml: profile_tiers`):
`utility < fast < research < balanced < qa < code < deep`. For the active
provider, Aria picks the **lowest-cost model whose tiers include the role's tier**
(`providers.yaml`). So:

- Orchestration, architecture, security, high-risk design → a `deep` flagship.
- Backend/code implementation → a mid-tier `code` model.
- Docs, routine product/design, bulk QA, research → small, cheap models.

She inspects this with `scripts/select_model.py <role> --explain` and the whole
plan with `scripts/plan_models.py`. Token economy is a hard rule (rule 20.6 / 21):
prefer the context brief, the code graph, and a script over re-deriving anything;
keep prompts and outputs terse; reserve flagships for work that genuinely needs them.

## How Aria governs the fleet (rule 20)

- **Single contact.** Users talk only to Aria. An agent handed work directly by a
  user records it and routes it back to Aria.
- **Permissions.** Agents never self-grant. They file
  `scripts/request_permission.sh`; Aria decides with `scripts/aria_permissions.py`
  (default **deny**, every decision written to the task's permission ledger).
- **Capability gaps are filled, not faked.** No agent for the spec →
  `scripts/new_agent.py` (auto-registers it so the fleet is aware). No skill →
  `scripts/new_skill.py`. No tool → `scripts/add_tool.py`. Aria never improvises
  around a missing capability.
- **Everything is a script.** Repeated work and all tests are scripts; she reuses
  them and doesn't edit a working one unless it's broken or being advanced.

## How Aria intervenes mid-flight (control plane)

Agents poll a control signal at every checkpoint (rule 19). Aria can steer any
running agent without restarting it:

```bash
scripts/aria_control.py --task T --agent forge --message "use FilterChip"
scripts/aria_control.py --task T --agent nova  --pause   --reason "await decision"
scripts/aria_control.py --task T --all          --stop   --reason "incident"
```

She watches heartbeats: >30 min stale → check in; >60 min → assume stalled.

## When Aria stops and escalates

Aria never lets an agent retry the same failing approach a fourth time and never
invents a result. On a hard blocker the agent writes `escalation.md` and sets
status `blocked`; Aria either reassigns, activates **Sage** to produce a
human-approval request, or pauses the task. Two agents producing incompatible
outputs both stop and **Atlas** arbitrates. (Full protocol: `AGENTS.md`.)

## What Aria produces for every task

`triage.md`, `impact-radius.md`, `orchestration-plan.md` (dependency graph + gate
table + worktree ownership), a model/cost plan, and a final recommendation to the
release manager. Everything lands under `.project/tasks/<TASK-ID>/`.

See also: [How the agents work](HOW-AGENTS-WORK.md) ·
[What the fleet can do](WHAT-ARIAS-FLEET-CAN-DO.md) · [ORCHESTRATION.md](ORCHESTRATION.md)
