---
name: browser-exploration
description: Recursively explore UI states by persona, record every interaction, avoid loops and produce screenshots, logs and defects.
---

# Recursive browser exploration

For each state, record persona, tenant, URL, route parameters, visible controls, permissions and a stable state fingerprint. Explore one unvisited interaction, capture before/after screenshots, console/network errors, expected and actual result, and enqueue new states.

## Termination criteria

Stop exploration when **any** of the following conditions is met:

1. **Coverage complete** — all reachable states for the assigned persona and scope are visited (fingerprint queue is empty).
2. **Depth limit** — exploration depth exceeds 8 levels from the entry point URL.
3. **Page limit** — 150 unique page states have been recorded for the current persona.
4. **Time limit** — elapsed wall-clock time for the persona run exceeds 45 minutes.
5. **Budget signal** — the QA Lead (Scout) emits a `coverage-sufficient` signal in the task artifact.
6. **Safety boundary** — a state would require destructive, financial or remote-device action; record it as a boundary and stop that branch.
7. **Loop detection** — the same fingerprint is reached by three distinct paths; mark it as a convergence point and stop re-exploring.

## On termination

Write a `browser-exploration-summary.md` to `.project/tasks/<TASK-ID>/evidence/` containing:
- Termination reason
- States visited count
- Unique defects found
- Personas covered
- Unexplored states (if any, with reason)
- Total time and estimated cost

## Coverage signal

Scout (qa-lead) may write `.project/tasks/<TASK-ID>/coverage-sufficient.signal` with a list of persona slugs whose coverage is accepted. Rover stops exploration for those personas immediately.
