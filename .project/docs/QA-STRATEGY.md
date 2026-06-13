# QA strategy

## Recursive browser exploration

Represent the product as a graph of states and interactions. A state fingerprint should include route, stable query parameters, persona, tenant, modal/drawer state, selected tab, meaningful data state and permission context.

For every interaction capture:

- Persona and tenant
- Before screenshot
- Control and action
- Expected result
- Actual result
- After screenshot
- URL/route change
- Console errors
- Relevant network requests
- New states discovered

Use disposable test data for destructive paths and require approval for any action that can affect shared environments.

## RBAC coverage

Every high-risk feature requires both allow and deny tests through UI and direct API. Search, attachments, exports, bulk operations and AI/automation tools are mandatory dimensions.

## Evidence

Store evidence under `.project/tasks/<TASK-ID>/evidence/` using deterministic names.
