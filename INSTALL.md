# Aria's Agent Fleet — installation & first run

## 1. Copy into the repository

Place `.cursor/`, `.project/`, `AGENTS.md`, and `scripts/` in your repository root.

## 2. Pick your runtime

The fleet runs on Cursor, Claude Code, Codex, Kimi, or by hand. Detect or set it:

```bash
bash scripts/detect_runtime.sh          # auto-detects the installed CLI
export PROJECT_RUNTIME=claude-code      # or cursor | codex | kimi | manual
bash scripts/sync_runtime.sh $PROJECT_RUNTIME   # lay out the fleet for that runtime
```

## 3. Models and provider keys

- **Cursor:** edit `.project/config/model-routing.yaml` — replace `cursor_model_id`
  placeholders with the exact identifiers from your Cursor account (do not guess;
  display names and internal ids differ and change). Or run `scripts/setup_model_routing.sh`.
- **Claude Code / Codex / Kimi:** the model catalog is `.project/config/providers.yaml`.
  **Verify/update the model ids for your accounts** and export the provider API key:
  `ANTHROPIC_API_KEY` (claude-code), `OPENAI_API_KEY` (codex), `MOONSHOT_API_KEY` (kimi).
- See what will run and what it costs: `python3 scripts/plan_models.py`.

The orchestrator always picks the cheapest model whose capability tier covers the
role (see `profile_tiers` in model-routing.yaml and `providers.yaml`).

## 4. Validate

```bash
python3 scripts/validate_agent_package.py
```

## 5. Create a task workspace

```bash
python3 scripts/new_task.py TASK-1001 "Implement permission-aware saved filters"
```

The command creates `.project/tasks/TASK-1001/` with a task packet and evidence folders.

## 6. Launch agents

Agents run in two interchangeable modes, selected with `PROJECT_AGENT_MODE`:

```bash
# IDE mode (default): prints the prompt + which model to pin + which worktree to open
scripts/start_orchestrator.sh TASK-1001            # start Aria
scripts/launch_agent.sh TASK-1001 backend-lead     # start any single agent

# CLI mode: runs the agent headlessly via the Cursor CLI (cursor-agent)
PROJECT_AGENT_MODE=cli scripts/start_orchestrator.sh TASK-1001
PROJECT_AGENT_MODE=cli scripts/launch_agent.sh TASK-1001 backend-lead
```

For CLI mode, install the Cursor CLI (`cursor-agent`, https://cursor.com/cli) and set
`CURSOR_API_KEY`. Write-capable agents are launched inside their own git worktree with
`--force`; read-only agents (orchestrator, architects, QA, security) run in the repo root.

For important cross-model roles, prefer separate top-level sessions / processes:

- Opus: orchestrator, architect, frontend lead, security reviewer
- GPT Codex: backend, platform, database, integration and release
- Gemini Pro: QA planning and visual/accessibility analysis
- Gemini Flash: recursive browser exploration and market research

Use Cursor subagents for bounded exploration within a parent session, but use model-pinned top-level agents for responsibilities where the chosen model is a hard requirement.

## 7. Worktrees

```bash
scripts/create_agent_worktree.sh TASK-1001 frontend-lead
scripts/create_agent_worktree.sh TASK-1001 backend-lead
```

## 8. Start orchestration

Give the orchestrator:

```text
Use .project/tasks/TASK-1001/task-packet.yaml.
Classify the change, identify affected products and shared services, assemble the minimum required squad, and write the execution graph to orchestration-plan.md. Do not modify production code.
```
