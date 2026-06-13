# Orchestration protocol

## Step 1: intake

The human owner creates a task packet with the problem, products, personas, acceptance criteria and known constraints.

## Step 2: triage

The Chief Orchestrator identifies affected products, shared capabilities, risks and required gates. It chooses the minimum squad.

## Step 3: product and architecture

Product agents clarify behaviour. Architects define boundaries and contracts. Frontend and backend work starts only after the relevant contract is frozen.

## Step 4: isolated implementation

Each write-capable agent receives one worktree and one path scope. Agents do not share worktrees.

## Step 5: integration

The Integration Manager combines approved branches, resolves conflicts without redesigning requirements, and runs integrated tests.

## Step 6: independent verification

QA reviews the integrated result. Security reviews the integrated result when triggered. Documentation and SEO review public or user-visible changes.

## Step 7: release

The Release Manager verifies evidence and requests human approval where required. Production deployment remains a human-authorized operation.

## Communication medium

Agents communicate through versioned task artifacts, not assumptions from hidden chat history. Every handoff uses `.project/templates/agent-handoff.md`.
