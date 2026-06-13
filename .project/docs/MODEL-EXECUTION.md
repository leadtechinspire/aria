# Model-pinned execution

## Why top-level agents are recommended

Cursor subagents are useful for bounded context delegation, but model routing may depend on the current release, account and feature mode. For roles where model selection is important, create a separate top-level Agent session or Cloud Agent and explicitly select the assigned model.

## Recommended launch pattern

- Chief Orchestrator: Claude Opus
- Architect: Claude Opus
- Frontend Lead: Claude Opus
- Backend Lead: GPT Codex
- QA Lead: Gemini Pro
- Browser QA: Gemini Flash
- Security Reviewer: Claude Opus
- Market Researcher: Gemini Flash
- Technical SEO: GPT Codex

## Shared coordination

Each agent reads the task packet and writes its artifacts to the task directory. Write-capable agents use isolated worktrees. The orchestrator reads status artifacts and assigns next work; it does not depend on hidden cross-session context.

## Cost policy

Use Opus at decision and review points. Delegate repetitive implementation to Composer or smaller models. Stop repeated failed loops and escalate with evidence rather than spending indefinitely.
