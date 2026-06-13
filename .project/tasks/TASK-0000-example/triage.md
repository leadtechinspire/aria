# Triage — TASK-0000-example

**Triaged by:** Aria (orchestrator)  
**Date:** 2026-06-13

---

## Problem (one testable paragraph)

A project member on a project board needs to save named filter combinations and retrieve them later. Saved filters must enforce the project's RBAC: a private filter is visible only to its creator; a shared filter is visible only to project members with viewer-or-above access. All filter operations are audited. No filter may expose data about another project or another user's private filters.

---

## Affected products and shared capabilities

| Area | Detail |
|---|---|
| Product area | Boards module |
| Shared RBAC | Permission check on every read/write/delete |
| Shared Audit | Audit log entries for create, update, delete |
| Shared Search | Filters may be indexed for quick lookup |
| Shared Forms | Filter save form uses shared field components |

---

## Personas impacted

- project_member — primary creator and consumer
- project_administrator — manages shared filters
- product_administrator — manages all filters cross-project
- read_only_executive — read shared, no write

---

## Risk classification

**Medium**

Reasons:
- New RBAC-enforced user-owned records (cross-project isolation required)
- Audit trail required
- Direct API access must return 403/404 correctly (no information leakage)
- No destructive, financial or remote-device actions

---

## Mandatory gates

| Gate | Required | Trigger |
|---|---|---|
| Product spec | ✅ | Always |
| Architecture review | ✅ | New shared schema, RBAC |
| Build | ✅ | Always |
| QA | ✅ | Always |
| Security review | ✅ | RBAC + tenant isolation |
| Documentation | ✅ | New user-facing feature |
| SEO | ❌ | No public-facing page |
| Release | ✅ | Always |

---

## Minimum viable squad

| Agent | Name | Role |
|---|---|---|
| aria | Aria | Coordination |
| portfolio-product-director | Vera | Requirements & acceptance criteria |
| chief-solution-architect | Atlas | Schema, API contract, RBAC design |
| backend-lead | Forge | API + RBAC implementation |
| frontend-lead | Nova | Board filter UI |
| database-migration-engineer | Shift | Filters table migration |
| qa-lead | Scout | Test strategy |
| rbac-persona-qa | Prism | Permission boundary tests |
| security-reviewer | Shield | RBAC + isolation review |
| documentation-agent | Scribe | User and API docs |
| integration-manager | Bridge | Branch integration |
| release-manager | Helm | Release checklist |

Agents **not** activated: Canvas, Blaze, Anchor, Bedrock, Rover, Lens, Beacon, Trace, Quill, Pulse, Signal, Apex, Lumis.

---

## Open human decision

> **Should shared filters be visible to external collaborators with viewer access?**

This decision must be made before Atlas freezes the RBAC matrix. Sage will produce `human-approval-request.md` if not resolved within this session.
