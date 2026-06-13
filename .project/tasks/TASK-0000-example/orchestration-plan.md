# Orchestration plan — TASK-0000-example

**Orchestrator:** Aria  
**Date:** 2026-06-13  
**Status:** ready_for_build (pending human decision on external collaborator access)

---

## Dependency graph

```
[Vera] product-spec
    │
    ▼
[Atlas] architecture + RBAC matrix + API contract  ◄── [Sage] human decision (external_collab)
    │
    ├──────────────────────┐
    ▼                      ▼
[Forge] backend API    [Shift] DB migration
    │                      │
    └──────────┬───────────┘
               ▼
           [Nova] frontend UI
               │
               ▼
           [Bridge] integration branch
               │
    ┌──────────┼──────────┐
    ▼          ▼          ▼
[Scout]     [Prism]   [Shield]
QA plan    RBAC QA   Security
    │          │          │
    └──────────┴──────────┘
               ▼
           [Scribe] docs
               │
               ▼
            [Helm] release checklist
               │
               ▼
           🧑 human approval → deploy
```

---

## Agent assignments

### Phase 1 — Product & Architecture (parallel after human decision)

**Vera** → `product-spec.md`
- Input: task-packet.yaml, triage.md
- Output: detailed acceptance criteria, permission matrix, success metrics
- Frozen contract: acceptance criteria signed off before Phase 2

**Sage** (if needed) → `human-approval-request.md`
- Input: triage.md open human decision
- Output: structured approval request for external_collaborator filter visibility
- Unblocks: Atlas RBAC matrix

**Atlas** → `architecture-plan.md`, `api-contract.yaml`, `rbac-matrix.md`
- Input: product-spec.md, human-decision.md
- Output: filters table schema, REST API spec, RBAC decision table
- Constraint: freeze API contract before Forge and Nova start

---

### Phase 2 — Implementation (parallel after contract freeze)

**Forge** — worktree: `task-0000-backend`
- Scope: `services/filters/`, `api/routes/filters.ts`, RBAC middleware hook
- Input: api-contract.yaml, rbac-matrix.md
- Tests: unit + integration, 403/404 boundary tests

**Shift** — worktree: `task-0000-migration`
- Scope: `db/migrations/YYYYMMDD_add_saved_filters.sql`
- Input: architecture-plan.md filters schema
- Deliverable: migration file, rollback script, volume test evidence

**Nova** — worktree: `task-0000-frontend`
- Scope: `apps/software/components/BoardFilters/`
- Input: api-contract.yaml, product-spec.md UX notes
- Tests: component tests, empty/error/loading states

---

### Phase 3 — Integration

**Bridge**
- Merge: task-0000-backend + task-0000-migration + task-0000-frontend → `task-0000-integration`
- Run: full test suite on integration branch
- Output: integration-report.md, pull request description

---

### Phase 4 — Verification (parallel)

**Scout** — qa-plan.md, coverage matrix
**Prism** — rbac-test-results.md (all 4 personas × all 11 dimensions)
**Shield** — security-review.md (RBAC, tenant isolation, audit log completeness)
**Scribe** — user-docs, api-docs update

---

### Phase 5 — Release

**Helm** — release-checklist.md
- Verify all Phase 4 artifacts
- Confirm rollback plan (migration is additive; rollback = drop table + remove routes)
- Prepare human approval request for production deployment

---

## Worktree ownership

| Worktree | Owner | Scope |
|---|---|---|
| task-0000-backend | Forge | services/filters/, api/routes/filters.ts |
| task-0000-migration | Shift | db/migrations/ |
| task-0000-frontend | Nova | apps/software/components/BoardFilters/ |
| task-0000-integration | Bridge | merged result |

No two agents share a worktree.

---

## Gate status

| Gate | Status | Owner |
|---|---|---|
| Product spec | ⏳ pending | Vera |
| Human decision | ⏳ pending | Sage → human |
| Architecture | ⏳ blocked by human decision | Atlas |
| Build | ⏳ blocked by contract freeze | Forge, Shift, Nova |
| Integration | ⏳ pending | Bridge |
| QA | ⏳ pending | Scout, Prism |
| Security | ⏳ pending | Shield |
| Docs | ⏳ pending | Scribe |
| Release | ⏳ pending | Helm |
