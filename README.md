# Aria's Agent Fleet

> **Autonomous multi-agent AI engineering team for any codebase — runs on Cursor, Claude Code, Codex, and Kimi.**

![Agents](https://img.shields.io/badge/agents-30-blue) ![Rules](https://img.shields.io/badge/rules-20-green) ![Skills](https://img.shields.io/badge/skills-12-orange) ![Runtimes](https://img.shields.io/badge/runtimes-Cursor%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Kimi-purple) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

An autonomous, project-agnostic multi-agent engineering organisation led by **Aria**. Drop it into any repository and you get 30 named AI agents, 20 governance rules, 12 reusable skills, a live command-centre dashboard, a persistent knowledge graph, an autonomous pipeline, and a full control plane — running on whatever agent runtime you use — Cursor, Claude Code, Codex or Kimi — with the orchestrator picking the cheapest capable model for each role on that runtime.

## Who is this for?

- **Engineering teams** who want an AI agent fleet that ships features end-to-end without manual prompt engineering per task
- **Solo developers** who want a full autonomous AI engineering team — frontend, backend, QA, security, SEO, and release — in a single drop-in package
- **AI-native startups** looking for a production-ready multi-agent orchestration system with governance, cost control, and human approval gates built in
- **Platform engineers** evaluating LLM orchestration frameworks across Cursor, Claude Code, OpenAI Codex, or Kimi

---

## In 60 seconds

You talk to one agent: **`@aria`**. You give her a goal; she turns it into a
planned, reviewed, evidence-backed result.

- **Aria (the orchestrator)** triages your request into a single testable task,
  reads the code graph for the impact radius, assembles the *minimum* squad, picks
  the *cheapest capable* model per role for your runtime, then launches and
  coordinates the team to completion. She never writes production code, never lets
  an agent approve its own work, and brokers every permission. →
  [How Aria thinks and works](.project/docs/HOW-ARIA-WORKS.md)
- **The agents** are 29 specialists (architecture, frontend, backend, data, QA,
  security, release, SEO, docs…). Each owns one area, runs in its own session
  (write-capable ones in their own git worktree), warm-starts with a context brief,
  works under a scope lock with checkpoints, and ends with a completion report and a
  ready signal. Users never address them — Aria summons them. →
  [How the agents work](.project/docs/HOW-AGENTS-WORK.md)
- **What it does for you** — ships features end-to-end, fixes prod issues, hardens
  security, migrates data safely, grows the public surface — wherever you work, at
  the lowest model cost that still does the job. →
  [What Aria's Fleet can do](.project/docs/WHAT-ARIAS-FLEET-CAN-DO.md)

```text
@aria add permission-aware saved filters to the boards module
```

## Documentation

- [How Aria thinks and works](.project/docs/HOW-ARIA-WORKS.md)
- [How the agents work](.project/docs/HOW-AGENTS-WORK.md)
- [What Aria's Fleet can do](.project/docs/WHAT-ARIAS-FLEET-CAN-DO.md)
- [What goes to which model and why](.project/docs/MODEL-ROUTING.md) — tier→model map (Haiku vs Opus) + lite triage
- [Docs index](.project/docs/README.md) · [Constitution (`AGENTS.md`)](AGENTS.md) · [Install](INSTALL.md)

---

## Architecture at a glance

**The loop Aria runs for every request** — you only touch the two ends (`@aria …` and approvals):

```mermaid
flowchart LR
  U["You: @aria goal"] --> A["Aria<br/>orchestrator"]
  A --> T["triage<br/>one testable task"]
  T --> I["impact radius<br/>from code graph"]
  I --> P["model plan<br/>cheapest capable per role"]
  P --> O["orchestration plan<br/>squad, gates, worktrees"]
  O --> L["launch squad"]
  L --> G{"gates<br/>QA · security · migration"}
  G -->|pass| R["release recommendation"]
  G -->|block| E["escalation"]
  E --> A
  R --> U
```

**The fleet is hub-and-spoke** — the user talks only to Aria; Aria summons the specialists:

```mermaid
flowchart TB
  U["You"] -->|"@aria only"| ARIA["Aria — orchestrator"]
  ARIA --> STR["Strategy<br/>Vera · Sage · Mnemo"]
  ARIA --> ARCH["Architecture<br/>Atlas · Cipher · Nexus · Canvas"]
  ARIA --> IMPL["Implementation<br/>Nova · Forge · Bedrock · Shift<br/>Bridge · Anchor · Blaze · Pixel · Lumis · Apex"]
  ARIA --> QA["Quality<br/>Scout · Rover · Prism · Lens"]
  ARIA --> REL["Release & Security<br/>Shield · Helm"]
  ARIA --> GROW["Growth & Docs<br/>Beacon · Trace · Quill · Pulse · Signal · Scribe"]
```

Each spoke runs in its own session (write-capable agents in their own git worktree),
on the cheapest capable model for your runtime. Details:
[How Aria works](.project/docs/HOW-ARIA-WORKS.md) ·
[How the agents work](.project/docs/HOW-AGENTS-WORK.md).

---

## Quick start

```bash
# 1. Copy into your repo
cp -R .cursor /path/to/your-repo/
cp -R .project /path/to/your-repo/
cp -R scripts /path/to/your-repo/
cp -R docker  /path/to/your-repo/
cp AGENTS.md  /path/to/your-repo/

# 2. Install Playwright for browser access
npx playwright install chromium

# 3. Set up model IDs
bash scripts/setup_model_routing.sh

# 4. Validate
python3 scripts/validate_agent_package.py

# 5. Create your first task
python3 scripts/new_task.py TASK-1001 "Your task title"

# 6. Launch the dashboard
bash scripts/launch_dashboard.sh
```

Open `.project/dashboard/index.html` in your browser. The dashboard auto-refreshes every 10 seconds from the API server.

### Summon Aria with `@aria` (any runtime)

`@aria` is the only handle you need. Type `@aria <your request>` and the
orchestrator triages it, picks the cheapest capable models, and summons the team
— you only ever talk to Aria.

```text
@aria add permission-aware saved filters to the boards module
```

- **Cursor / Claude Code:** `@aria` is a native agent (`scripts/sync_runtime.sh`
  mirrors it into `.claude/agents/`).
- **Codex / Kimi / anything:** `AGENTS.md` tells the model to adopt the Aria role
  on `@aria`.
- **Terminal:** `./fleet orchestrate TASK-1001 "title"`.

The launcher accepts `@aria`, a persona (`forge`), or a role slug (`backend-lead`).

### Shortcuts: `./fleet` and `make`

Every common action has a short form. `./fleet help` lists them.

```bash
./fleet status                         # agents, skills, tools, runtime, API keys
./fleet plan --runtime claude-code     # per-role model + relative cost
./fleet orchestrate TASK-1001 "Title"  # start Aria
./fleet run TASK-1001 backend-lead     # launch one agent (any runtime/mode)
./fleet next TASK-1001                 # advance the pipeline
./fleet cost TASK-1001                 # recorded spend for a task
./fleet test                           # end-to-end self-test
# make equivalents: make status | make plan | make run TASK=.. AGENT=.. | make cost TASK=..
```

---

## Run from the IDE or the CLI

The same agents — Aria and the whole team — run in two interchangeable modes. The
mode is chosen with one environment variable, `PROJECT_AGENT_MODE`:

| | `PROJECT_AGENT_MODE=ide` (default) | `PROJECT_AGENT_MODE=cli` |
|---|---|---|
| Where it runs | You open the session in Cursor | Headless via the Cursor Agent CLI |
| What the scripts do | Print the exact opening prompt + which model to pin + which worktree to open | Launch `cursor-agent -p ...` for you (write agents in their own worktree with `--force`) |
| Best for | Hands-on, reviewing as you go | Automation, CI/CD, the Docker supervisor, running the whole squad unattended |

Both modes share everything else: the same `.cursor/agents/` definitions, the same
`model-routing.yaml`, the same warm-start, control signals, and task workspace.

```bash
# Kick off the orchestrator (Aria) for a task — IDE mode prints the prompt to paste,
# CLI mode launches her headlessly.
scripts/start_orchestrator.sh TASK-1001 "Your task title"
PROJECT_AGENT_MODE=cli scripts/start_orchestrator.sh TASK-1001

# Launch any single agent, either mode:
scripts/launch_agent.sh TASK-1001 backend-lead                 # IDE: prints prompt + model + worktree
PROJECT_AGENT_MODE=cli scripts/launch_agent.sh TASK-1001 backend-lead   # CLI: runs cursor-agent

# Advance the whole pipeline (launches every ready agent in the chosen mode):
PROJECT_AGENT_MODE=cli scripts/run_next_agents.sh TASK-1001
```

**CLI prerequisites:** install the Cursor CLI (`cursor-agent`, see https://cursor.com/cli),
set `CURSOR_API_KEY` for headless/CI use, and fill in real model IDs with
`scripts/setup_model_routing.sh` (or export `CURSOR_MODEL_ID_OPUS`, `CURSOR_MODEL_ID_GPT_BACKEND`, …).
If a model ID is unset, CLI mode falls back to your account default and tells you which
profile to pin; IDE mode tells you which model to choose. To use a different launcher
binary, set `CURSOR_AGENT_BIN`, or override the whole command with `PROJECT_AGENT_CMD`
(use `{MODEL}` where the model id should go).

---

## Run on any runtime (Cursor · Claude Code · Codex · Kimi)

The same fleet runs on any harness. The orchestrator detects the active runtime,
resolves each role to the **cheapest model that can do the job** on that runtime's
provider, and launches via the right CLI.

```bash
scripts/detect_runtime.sh                 # PROJECT_RUNTIME, or auto-detect installed CLI
python3 scripts/fleet_status.py           # agents, skills, tools, runtime, API-key status
python3 scripts/plan_models.py            # per-role model + relative cost for this runtime
scripts/sync_runtime.sh claude-code       # materialise the fleet into a runtime's layout
PROJECT_RUNTIME=codex scripts/launch_agent.sh TASK-1001 backend-lead   # run on Codex
```

| Runtime | Provider | Launch | Agent config it reads |
|---|---|---|---|
| `cursor` | Cursor models | `cursor-agent -p` | `.cursor/` (native) |
| `claude-code` | Anthropic | `claude -p --model …` | `CLAUDE.md`, `.claude/*`, `.mcp.json` |
| `codex` | OpenAI | `codex exec --model …` | `AGENTS.md` (native) |
| `kimi` | Moonshot | `kimi --print --model …` | `AGENTS.md`, `.mcp.json` |
| `manual` | — | prints the prompt + model | any |

**Model economy.** Each role has a capability *tier*
(`.project/config/model-routing.yaml` → `profile_tiers`); for the active provider
the orchestrator picks the lowest-cost model whose tiers cover it
(`.project/config/providers.yaml`). Flagship `deep` models are reserved for
orchestration, architecture, security and high-risk work — everything else uses
smaller, cheaper models. Override with `MODEL_<PROVIDER>_<TIER>` or
`CURSOR_MODEL_ID_*`. Set the provider API key (`ANTHROPIC_API_KEY`,
`OPENAI_API_KEY`, `MOONSHOT_API_KEY`) for headless runs. **Verify/update the model
ids in `providers.yaml` for your accounts** — names change.

---

## How to use in Cursor

### Opening an agent session

Every agent is defined in `.cursor/agents/<slug>.md`. In Cursor:

1. Open the Agents panel
2. Select the agent by name (e.g. `aria`)
3. Pin it to the model listed in `.project/config/model-routing.yaml`
4. Before starting work, run the warm-start script:

```bash
bash scripts/warm_start_agent.sh TASK-1001 backend-lead
# Prints the exact opening prompt to paste into the agent
```

Paste the printed prompt as the agent's first message. This loads context, declares scope, and initialises control signals — agents should never cold-start.

### The `.cursor/mcp.json`

The package ships a `.cursor/mcp.json` that configures three MCP servers Cursor agents use:

- **playwright-browser** — full browser control via headless Chromium (for Rover, Pulse, Apex, etc.)
- **task-state** — live read/write access to the SQLite task state database
- **code-graph** — query the living code dependency graph without grepping

Copy `.cursor/mcp.json` into your repo root or merge it with your existing MCP config.

### Running multiple agents in parallel

Each write-capable agent gets its own git worktree:

```bash
bash scripts/create_agent_worktree.sh TASK-1001 backend-lead
bash scripts/create_agent_worktree.sh TASK-1001 frontend-lead
bash scripts/create_agent_worktree.sh TASK-1001 database-migration-engineer
```

Open a separate Cursor window per agent, each pointed at its worktree. Read-only agents (architects, QA, security) can share the main repo window.

---

## Aria — the Chief Orchestrator

**Name:** Aria | **Slug:** `aria` | **Model:** Opus

Aria is the single coordination layer. She does not write production code. Her job is to turn a task packet into a running execution graph and keep it moving.

### What Aria does on session start

```
1. python3 scripts/build_code_graph.py --incremental   ← refresh code graph
2. bash scripts/launch_dashboard.sh --no-scan           ← start command centre
3. Check .project/tasks/pending-triage.signal             ← pick up auto-generated tasks
4. Check all escalation.md files                        ← acknowledge and route
5. bash scripts/run_next_agents.sh <TASK-ID>            ← advance blocked pipelines
```

### How Aria plans a task

```
Task packet → triage.md → orchestration-plan.md → worktree assignments → warm_start each agent
```

Before assigning any implementation work, Aria reads the code graph to produce an **impact radius** — which files, APIs, and tests will be affected — so agents never guess what will break.

### Aria's control plane

Aria can reach into any running agent session mid-flight using `aria_control.py`:

```bash
# Send a message (agent reads and continues)
python3 scripts/aria_control.py --task TASK-1001 --agent forge \
  --message "Use FilterChip from src/components/ui/ — don't build your own"

# Pause an agent at its next checkpoint
python3 scripts/aria_control.py --task TASK-1001 --agent nova \
  --pause --reason "Human decision pending on external collaborator access"

# Stop an agent and preserve its work
python3 scripts/aria_control.py --task TASK-1001 --agent shift \
  --stop --reason "Contract conflict detected" --preserve-work

# Emergency: stop all agents on a task
python3 scripts/aria_control.py --task TASK-1001 --all \
  --stop --reason "Production incident"

# View all agents and their signal status
python3 scripts/aria_control.py --task TASK-1001 --list
```

Agents poll their control signal file at every checkpoint (rule 19). Aria monitors heartbeat files — 30 min stale means check in; 60 min stale means assume stalled.

---

## Agent roster

30 agents across 7 functional groups. Every agent has a unique name, a model assignment, a `readonly` flag, and (for browser-capable agents) a `browser_access` level.

### Orchestration & strategy

| Name | Slug | Model | R/W | Browser |
|---|---|---|---|---|
| **Aria** | aria | opus | read | read_only |
| **Vera** | portfolio-product-director | opus | read | — |
| **Sage** | human-liaison | sonnet | read | — |
| **Mnemo** | memory-keeper | sonnet | write | — |

**Sage** structures every human decision into one question with 2–4 options. Before raising a request, Sage checks Mnemo's decision memory — if a similar decision was made before, it presents the precedent rather than a fresh question.

**Mnemo** maintains the persistent knowledge graph at `.project/knowledge/`. After every completed task it extracts facts, decisions, and patterns. Before every new task it writes per-agent context briefs so agents start with pre-loaded context instead of reading the entire codebase.

### Architecture

| Name | Slug | Model | R/W |
|---|---|---|---|
| **Atlas** | chief-solution-architect | opus | read |
| **Cipher** | identity-rbac-architect | opus | read |
| **Nexus** | data-architect | opus | read |
| **Canvas** | ux-design-architect | opus | read |

All architecture agents are `readonly: true` — they produce plans, ADRs, and contracts; they never touch production code. Atlas arbitrates contract conflicts between implementation agents.

### Implementation

| Name | Slug | Model | R/W | Browser |
|---|---|---|---|---|
| **Nova** | frontend-lead | opus | write | — |
| **Lumis** | elite-frontend-experience | opus | write | read_only |
| **Apex** | elite-homepage-design | opus | write | read_only |
| **Pixel** | frontend-worker | composer | write | — |
| **Forge** | backend-lead | gpt_backend | write | — |
| **Bedrock** | platform-engineer | gpt_backend | write | — |
| **Shift** | database-migration-engineer | gpt_backend | write | — |
| **Bridge** | integration-manager | gpt_backend | write | — |
| **Anchor** | infrastructure-sre | gpt_backend | write | read_only |
| **Blaze** | performance-engineer | gpt_backend | write | — |

**Lumis** runs a mandatory 6-step design process before writing a line of code: ground the brief → aesthetic direction (with a banned-defaults blacklist) → token system (actual values, not adjectives) → wireframe → copy → build and critique. Deployed for complex dashboards, signature product moments, and any surface where execution must be exceptional.

**Apex** inherits Lumis's full process and adds homepage-specific constraints: four-act narrative arc (problem → product in motion → proof → starting path), strict visual direction (operational infrastructure aesthetic — no startup energy), and hard gates requiring Beacon's SEO sign-off and Signal's AI-visibility review before anything ships.

**Shift** uses expand-migrate-contract for schema changes. Every migration requires: forward validation queries, rollback/compensating recovery, volume test evidence, and never runs against production from an agent session.

### QA

| Name | Slug | Model | R/W | Browser |
|---|---|---|---|---|
| **Scout** | qa-lead | gemini_qa | read | — |
| **Rover** | browser-exploration-qa | gemini_bulk | read | **full** |
| **Prism** | rbac-persona-qa | gemini_qa | read | — |
| **Lens** | visual-accessibility-qa | gemini_qa | read | — |

**Rover** has full browser access — it can navigate, click, fill forms, run JS, and capture screenshots in the dev/staging environment. It follows the recursive exploration protocol with hard termination criteria: depth 8, 150 page states, 45 minutes, or Scout's coverage-sufficient signal.

**Prism** tests every feature against the full persona × dimension RBAC matrix defined in `.project/config/qa-personas.yaml`. Dimensions include direct URL access, API authorization, search results, export access, bulk actions, and cross-tenant isolation.

### Release & security

| Name | Slug | Model | R/W |
|---|---|---|---|
| **Shield** | security-reviewer | opus | read |
| **Helm** | release-manager | gpt_backend | read |

Shield performs independent threat, authorization, data-flow, and abuse-case review. Shield cannot write the code it reviews and cannot approve its own remediation. Security review is triggered automatically when any of these are touched: auth, RBAC, tenancy, finance, exports, destructive operations, AI/automation tooling, or external sharing.

### SEO, content & research

| Name | Slug | Model | R/W | Browser |
|---|---|---|---|---|
| **Beacon** | seo-director | sonnet | read | — |
| **Trace** | technical-seo | gpt_backend | write | read_only |
| **Quill** | content-strategist | sonnet | read | — |
| **Pulse** | market-researcher | gemini_research | read | read_only |
| **Signal** | ai-visibility | gemini_research | read | read_only |
| **Scribe** | documentation-agent | sonnet | write | — |

### Product/domain agents (add your own)

No product-specific agents are bundled — this package is project-agnostic. For each
product area or domain of your project, add a `readonly: true` `product-<domain>`
agent under `.cursor/agents/` that owns requirements, personas, acceptance criteria,
and cross-feature consistency, and register it in
`.project/config/model-routing.yaml`. Use the shared roles above as the engineering
team that builds against those specs.

---

## Agent permissions

Defined in `.project/config/agent-permissions.yaml`.

| Role group | Repo | Code | Merge | Deploy |
|---|---|---|---|---|
| aria | read | deny | deny | deny |
| architects | read | deny | deny | deny |
| product agents | read | deny | deny | deny |
| implementation agents | scoped write | — | deny | deny |
| qa agents | read | deny | deny | deny |
| security reviewer | read | deny | deny | deny |
| integration manager | branch write | — | PR only | deny |
| release manager | read | — | human-approved | deny |
| human owner | admin | allow | allow | allow |

Mandatory human approval is required for: auth changes, RBAC/tenant changes, financial actions, remote device actions, destructive bulk operations, production data migrations, AI/automation tool permission changes, external data exports, and production deployment.

---

## The 20 rules

Rules in `.cursor/rules/` are injected into agent context by Cursor. `alwaysApply: true` rules load in every session.

| # | File | Always | Purpose |
|---|---|---|---|
| 00 | constitution | ✅ | Non-negotiable engineering principles |
| 01 | orchestration | — | Task decomposition, handoffs, escalation protocol |
| 02 | architecture-boundaries | — | Service boundaries and contract rules |
| 03 | security-rbac | ✅ | Authorization requirements for all code |
| 05 | testing-evidence | — | Test and evidence requirements |
| 06 | ui-design-system | — | Design token and component rules |
| 07 | api-backend | — | API and backend conventions |
| 08 | database-migrations | — | Safe migration protocol |
| 10 | seo-public-web | — | SEO and public page requirements |
| 11 | documentation | — | Documentation standards |
| 12 | release-gate | — | Release readiness checklist |
| 13 | cost-and-context | — | Multi-model cost control, 3-strike escalation |
| 14 | knowledge-graph | — | Mnemo context brief loading protocol |
| 15 | task-decomposition | — | 150-line limit, subtask protocol |
| 16 | browser-use | — | Playwright MCP safety and usage |
| 17 | agent-resilience | ✅ | Warm-start, scope lock, checkpoints, heartbeat |
| 18 | collaboration | ✅ | Hub-and-spoke vs peer consultation |
| 19 | control-plane | ✅ | Control signal polling protocol |
| 20 | fleet-governance | ✅ | Aria sole contact, permission brokering, capability gaps, script-first, token economy |
| 21 | runtime-and-model-economy | ✅ | Run on any runtime; cheapest capable model per role; token economy |

Rules 17, 18, 19, 20 and 21 are `alwaysApply: true` — they load in every agent session. Every agent automatically knows to check its control signal, write checkpoints, route decisions through Aria, and respect the governance doctrine.

---

## Skills

Skills in `.cursor/skills/` are reusable task templates agents invoke or slash commands trigger.

| Skill | Purpose |
|---|---|
| `ticket-triage` | Classify a task, identify affected products, assemble minimum squad |
| `agent-handoff` | Structured handoff with scope, evidence, and next owner |
| `architecture-plan` | Architecture review with ADR, contracts, failure modes |
| `api-development` | API implementation checklist (auth, idempotency, tests, docs) |
| `browser-exploration` | Recursive QA with termination criteria |
| `database-migration` | Safe migration (expand-migrate-contract) |
| `market-research` | Competitor and market analysis framework |
| `rbac-review` | RBAC matrix review — 20 personas × 11 dimensions |
| `release-validation` | Gate-by-gate release readiness verification |
| `security-review` | Threat model, authorization review, findings disposition |
| `seo-audit` | Crawlability, metadata, structured data, performance |
| `ui-development` | Frontend checklist (tokens, a11y, permission states) |

---

## Scripts

```bash
# Task management
python3 scripts/new_task.py TASK-1001 "Title"    # create task workspace
python3 scripts/task_status.py                          # view all task statuses
python3 scripts/validate_agent_package.py              # validate all config files

# Agent lifecycle (IDE or CLI — set PROJECT_AGENT_MODE=cli to run headlessly)
bash scripts/start_orchestrator.sh TASK-1001 "Title"    # kick off Aria for a task
bash scripts/launch_agent.sh TASK-1001 backend-lead     # launch one agent (dual-mode)
python3 scripts/resolve_model.py backend-lead           # show the agent's pinned model id
bash scripts/warm_start_agent.sh TASK-1001 backend-lead # prepare agent + print opening prompt
bash scripts/create_agent_worktree.sh TASK-1001 backend-lead  # isolated git worktree
bash scripts/run_next_agents.sh TASK-1001               # advance pipeline (launches ready agents)

# Dashboard
bash scripts/launch_dashboard.sh                        # start dashboard + API
python3 scripts/build_code_graph.py                    # full code graph scan
python3 scripts/build_code_graph.py --incremental      # changed files only
python3 scripts/build_code_graph.py --watch            # continuous watch mode

# Aria control plane
python3 scripts/aria_control.py --task TASK-1001 --list
python3 scripts/aria_control.py --task TASK-1001 --agent forge --message "..."
python3 scripts/aria_control.py --task TASK-1001 --agent nova --pause --reason "..."
python3 scripts/aria_control.py --task TASK-1001 --all --stop --reason "..."

# Autonomy
python3 scripts/event_router.py --payload '{"type":"ci_failure",...}'
bash scripts/post_deploy_monitor.sh TASK-1001 30        # watch SLOs for 30 min post-deploy
python3 scripts/detect_contract_drift.py --ci          # CI contract drift check
python3 scripts/calibrate_triggers.py                  # self-improvement calibration

# Runtime & model economy (rule 21)
bash scripts/detect_runtime.sh                          # active runtime (auto-detect)
python3 scripts/fleet_status.py                         # whole-fleet status + API keys
python3 scripts/plan_models.py --runtime claude-code    # per-role model + relative cost
python3 scripts/select_model.py backend-lead --explain  # one role's chosen model + why
bash scripts/sync_runtime.sh claude-code                # materialise fleet into a runtime layout

# Fleet governance & capabilities (rule 20)
python3 scripts/new_agent.py <slug> --name <Name> --model <profile> --role "..." [--write]  # create + register an agent
python3 scripts/new_skill.py <slug> --description "..."   # create a reusable skill
python3 scripts/add_tool.py <name> --command <cmd> --args "..."   # register an MCP tool
bash scripts/request_permission.sh TASK-1001 backend-lead "<permission>" "<reason>"  # agent → Aria
python3 scripts/aria_permissions.py --task TASK-1001 --list           # Aria reviews
python3 scripts/aria_permissions.py --task TASK-1001 --grant <id> --note "..."

# Tests (always via scripts — never ad-hoc commands)
bash scripts/e2e_test.sh                               # full package + workflow self-test

# Cost ledger (actual spend per run)
PROJECT_RECORD_COST=true PROJECT_AGENT_MODE=cli ./fleet run TASK-1001 backend-lead  # capture + record spend
python3 scripts/cost_report.py --task TASK-1001        # per-task spend summary
python3 scripts/cost_report.py --all                   # fleet-wide spend

# Git hooks
bash scripts/install_hooks.sh                          # install pre-push enforcement
```

---

## Dashboard

Start with `bash scripts/launch_dashboard.sh`. Opens at `.project/dashboard/index.html`, polls the API on `:7432` every 10 seconds.

**Tab 1 — Orchestration:** Aria as a glowing hub with active agents arranged around it. Agent cards show name, model, status, runtime, and token count. Task strip at the bottom shows risk level and escalation flags.

**Tab 2 — Memory:** Mnemo's knowledge graph. Overview, past decisions Sage recorded, learned patterns from completion reports. Product knowledge files appear as Mnemo populates them.

**Tab 3 — Code Graph:** D3.js force-directed spider web of the codebase. Blue = file, green = function, orange = API route, red = API call, purple = component. Click any node to highlight its connections. Filter by type, search by name or path. Rebuilds automatically every 60 seconds.

---

## Persistent memory and code graph

Mnemo maintains `.project/knowledge/` — all readable by any agent, no tooling required.

```
.project/knowledge/
├── graph.yaml                    ← knowledge graph index
├── platform/shared-capabilities.md  ← authoritative shared service descriptions
├── agents/context-briefs/        ← per-agent pre-loaded context (one per task)
├── agents/learned-patterns.md    ← recurring patterns from completion reports
├── tasks/decisions/              ← past human decisions (Sage reuses these)
└── code-graph/graph.json         ← live code dependency graph
```

`build_code_graph.py` maps the full codebase — file imports, function definitions, API routes, outbound API calls, cross-file function calls — for TypeScript, JavaScript, Python, and Go. Aria reads this before every orchestration plan and produces an impact radius so agents know exactly what will break before they change anything.

---

## Autonomous pipeline

The system advances without Aria actively polling every step.

**Event-driven tasks** — CI failures, CVEs, error spikes, latency breaches, and container failures auto-generate task packets via `event_router.py`. Six trigger types in `.project/config/event-triggers.yaml`.

**Pipeline advancement** — `run_next_agents.sh` reads the dependency graph and starts agents whose dependencies are satisfied, without Aria running.

**Post-deploy monitoring** — `post_deploy_monitor.sh` watches error rates and latency against SLO baselines for 30 minutes. Sustained breach auto-creates a rollback task.

**Auto-approval tiers** — docs, test additions, and patch bumps self-approve. Additive migrations need Shift + Atlas sign-off. Auth, finance, RBAC, and production deploy always require human approval.

**Self-improvement** — `calibrate_triggers.py` calculates gate false-positive rates and agent rework rates after every 10 tasks, producing a calibration report with proposed threshold changes.

---

## Docker stack

`docker/agent-supervisor.yml` adds four services to your Docker Compose stack:

```
agent-task-db      — SQLite state store (WAL mode, safe for concurrent agents)
agent-supervisor   — pipeline launcher (polls every 30 seconds)
agent-mnemo        — memory sidecar (watches for completion reports via inotify)
agent-event-relay  — webhook receiver on :9876 → event_router.py
```

```bash
docker-compose -f docker-compose.yml -f docker/agent-supervisor.yml up
```

Configuration: `.project/config/docker-environment.yaml`.

---

## Configuration reference

| File | Purpose |
|---|---|
| `.project/config/model-routing.yaml` | Model per agent, fallbacks, env-var overrides |
| `.project/config/agent-permissions.yaml` | Per-role permissions |
| `.project/config/quality-gates.yaml` | 16-stage lifecycle and gate triggers |
| `.project/config/product-map.yaml` | Template: your products/areas + shared capabilities |
| `.project/config/qa-personas.yaml` | 20 personas, 11 test dimensions |
| `.project/config/browser-access-policy.yaml` | Per-agent browser permissions |
| `.project/config/auto-approval-policy.yaml` | Risk-tiered approval tiers |
| `.project/config/slo-baselines.yaml` | Latency and error rate thresholds |
| `.project/config/event-triggers.yaml` | External signals → auto tasks |
| `.project/config/calibration-thresholds.yaml` | Gate and rework rate thresholds |
| `.project/config/docker-environment.yaml` | Container env vars and observability |

---

## Non-negotiable rules

1. Never weaken tenant isolation or authorization to make a feature easier.
2. Any AI or automation feature may only perform actions the authenticated user is authorized to perform.
3. UI visibility is not authorization — every backend operation enforces permissions independently.
4. No production code merges without reproducible tests and evidence.
5. No agent approves its own implementation, security remediation, or release.
6. Every schema migration requires forward validation, rollback, and data-impact notes.
7. Public pages require SEO, accessibility, analytics, and performance checks.
8. Cross-cutting behaviour uses shared services — never feature-local duplicates.
9. Feature behaviour is documented in acceptance criteria before implementation begins.
10. Agents declare uncertainty and never invent repository facts, credentials, or test results.

---

*Aria's Agent Fleet — 30 agents · 20 rules · 12 skills · 35 scripts · ./fleet + make · cost ledger · runs on Cursor · Claude Code · Codex · Kimi*
