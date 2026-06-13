---
name: ticket-triage
description: Classify a ticket, identify affected products and shared services, assign risk, and select the minimum required agent squad.
---

# Ticket triage

1. Read the task packet and linked evidence.
2. Rewrite the problem in one testable paragraph.
3. Identify affected products and shared platform capabilities.
4. Identify personas, permission boundaries and data impact.
5. Classify risk: low, medium, high or critical.
6. List mandatory gates and reviewers from `.project/config/quality-gates.yaml`.
7. Assemble the smallest viable squad.
8. Write the result to `triage.md`.

Never begin implementation during triage.
