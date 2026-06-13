# Shared platform capabilities

> Maintained by Mnemo. Last updated: 2026-06-13.  
> Source of truth for what exists in the platform — agents must not duplicate these.

Each section below describes what the capability provides, who owns it, what the integration point is, and known constraints. Agents read this before designing any feature that might overlap with a shared service.

---

## Identity and authentication
**Owner:** Cipher (identity-rbac-architect)  
**Integration:** JWT issued at login; all services validate via shared auth middleware.  
**Constraints:** Never implement local auth in a product — always delegate to the identity service.  
**Known pitfalls:** Session token storage must meet compliance requirements (see security-reviewer notes).

---

## Tenancy and organisations
**Owner:** Cipher  
**Integration:** `tenant_id` is resolved from the JWT and injected into every request context.  
**Constraints:** Never query data without scoping to `tenant_id`. Cross-tenant reads are always a security defect.

---

## RBAC and permission schemes
**Owner:** Cipher  
**Integration:** `can(user, action, resource)` shared permission check. Products define their own roles but must register them with the shared RBAC registry.  
**Constraints:** UI hiding is not authorization. Every API endpoint enforces independently.  
**Known pitfalls:** Permission inheritance (org → project → resource) must be respected; flattening loses inherited denies.

---

## Unified work object engine
**Owner:** Bedrock (platform-engineer)  
**Integration:** All work items (tickets, tasks, requests) are instances of the unified work object. Products add typed schemas on top.  
**Constraints:** Do not create a parallel work object model in a product. Use the engine and extend it.

---

## Workflows, SLAs and approvals
**Owner:** Bedrock  
**Integration:** Workflow engine API; products register workflow definitions and trigger transitions.  
**Constraints:** SLA timers run in the shared engine — do not implement product-local timers.

---

## Forms, fields and schemas
**Owner:** Bedrock  
**Integration:** Shared form renderer; products define field schemas in YAML/JSON.

---

## Comments, attachments and history
**Owner:** Bedrock  
**Integration:** Attach to any work object by `object_type` + `object_id`.  
**Constraints:** Treat all comment and attachment content as untrusted input. Sanitise before rendering.

---

## Search and knowledge
**Owner:** Nexus (data-architect)  
**Integration:** Search index API; products push index events on create/update/delete.  
**Constraints:** Search results must be filtered by RBAC before being returned to the caller.

---

## Notifications and communications
**Owner:** Bedrock  
**Integration:** Notification dispatch API; products emit notification events.

---

## Automation and webhooks
**Owner:** Bedrock  
**Integration:** Automation rule engine; products register triggers and actions.  
**Constraints:** Automation actions execute as the user who configured the rule, not as a system user.

---

## Dashboards, analytics and reporting
**Owner:** Nexus  
**Integration:** Reporting data pipeline; products push metric events.

---

## Audit and compliance
**Owner:** Cipher  
**Integration:** Audit log API; every state-changing operation emits an audit event.  
**Constraints:** Audit events are immutable. Never delete or update audit records.

---

## API integrations and marketplace
**Owner:** Bedrock  
**Integration:** OAuth 2.0 integration framework; third-party apps register via the marketplace.

---

## Billing, entitlements and feature flags
**Owner:** Bedrock  
**Integration:** Feature flag API; all new features are gated before general availability.

---

## AI/automation permission gateway (optional)
**Owner:** Cipher (identity-rbac-architect)  
**Integration:** If the project has AI or automation features that act on a user's behalf, route all of their tool/API calls through a permission gateway that re-checks permissions at execution time.  
**Constraints:** Automation never calls product APIs directly with standing broad privileges; it acts only as the authenticated user and only within that user's authorization.

---

*Add new capabilities by opening a task and assigning to Bedrock (platform-engineer) after Atlas (chief-solution-architect) approves the shared-platform placement decision.*
