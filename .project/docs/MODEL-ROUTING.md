# What goes to which model — and why

The fleet never hard-codes a vendor model. Each role declares a **capability tier**;
for whatever runtime you're on, the orchestrator picks the **cheapest model whose
tiers cover that role** (`.project/config/providers.yaml`). So the same role runs on
a small model on Anthropic, the equivalent small model on OpenAI, and so on.

Rule of thumb: **the cost of a mistake decides the model, not the size of the task.**
Work where a wrong call is expensive and hard to reverse goes to a flagship; work
that is well-scoped and low-blast-radius goes to a small, cheap model.

## The tiers, what runs there, and example models

| Tier | What kind of work | Example agents | Anthropic | OpenAI | Moonshot | Why this tier |
|---|---|---|---|---|---|---|
| **deep** | Orchestration (deep triage), architecture, RBAC/identity, data modelling, security review, elite design | Aria, Atlas, Cipher, Nexus, Canvas, Shield, Lumis, Apex | **Opus** | **GPT‑5.4** | Kimi (deep) | Hardest, cross‑domain reasoning; high blast radius; mistakes are costly and hard to undo |
| **code** | Backend/platform/DB/integration/release implementation, frontend lead | Forge, Bedrock, Shift, Bridge, Anchor, Blaze, Helm, Trace, Nova | Sonnet | GPT‑5.3‑codex | kimi‑for‑coding | Strong coding and tool use, but doesn't need full flagship reasoning |
| **qa** | Permission/persona testing, visual & accessibility analysis (often multimodal) | Scout, Prism, Lens | Sonnet→Opus | GPT‑5.4 | — | Careful boundary testing + image understanding |
| **balanced** | Product specs, docs, content, routine design, **lite‑triage Aria** | Vera, Sage, Quill, Scribe, Beacon, Pixel | **Haiku** | GPT‑5‑mini | Kimi K2.x | Clear, well‑scoped reasoning — cheap and fast is enough |
| **fast** | High‑volume browser/QA exploration, cheap iteration | Rover | **Haiku** | GPT‑5‑mini | Kimi K2.x | Lots of cheap turns; no deep reasoning per step |
| **research** | Market & competitor research, AI‑search visibility (long‑context reading) | Pulse, Signal | **Haiku** | GPT‑5‑mini | Kimi K2.x | Reading/summarising at volume; cheap |
| **utility** | Trivial edits, codegen, unit tests | (custom helpers) | **Haiku** | GPT‑5‑mini | Kimi K2.x | Mechanical; smallest model is fine |

(Exact ids live in `providers.yaml` — update them for your accounts. On Cursor,
models come from `model-routing.yaml`'s `cursor_model_id` instead.)

## So, concretely: Haiku vs Opus

**Goes to Haiku (small / balanced‑fast‑research‑utility):**
- "Fix a typo on the pricing page", "update the homepage copy", "bump the changelog".
- Docs, release notes, content, routine product write‑ups.
- Bulk QA exploration and market/AI‑visibility research.
- **Aria herself, when the request is light and low‑risk** (lite triage).

**Goes to Opus (deep):**
- Orchestrating anything non‑trivial; architecture and RBAC/identity design.
- Security reviews; data migrations' design; the elite homepage/UX surfaces.
- **Aria, when the request is risky or ambiguous** (auth, payments, schema/migration,
  production/destructive actions, refactors — or simply unclear).

## Lite triage (the cost control on Aria)

By default Aria is a `deep`‑tier agent, because orchestration is high‑leverage. But
not every request needs that. `scripts/triage_tier.py` classifies the request:

- **High‑risk signal** (auth, security, RBAC, tenancy, payments, migration,
  destructive/production, architecture/refactor) → **deep**.
- **Low‑risk signal** (typo, copy, docs, rename, version bump, dependency update,
  lint/format, changelog) → **lite** (Aria runs triage on `lite_tier`, default
  `balanced` → Haiku‑class).
- **No clear signal** (ambiguous) → **deep**. We never under‑power by guessing.

`scripts/start_orchestrator.sh` runs this automatically and downshifts Aria for
lite work; **if a lite‑triaged task turns out risky or ambiguous, Aria stops and
re‑triages at deep.** Toggle it in `model-routing.yaml`
(`orchestration.lite_triage_enabled`, `lite_tier`) or force a tier with
`PROJECT_TRIAGE_TIER`.

```bash
python3 scripts/triage_tier.py --explain "bump the changelog"     # lite
python3 scripts/triage_tier.py --explain "migrate the auth schema" # deep
python3 scripts/select_model.py aria --runtime claude-code --explain                 # deep model
PROJECT_TRIAGE_TIER=balanced python3 scripts/select_model.py aria --runtime claude-code --explain  # lite model
python3 scripts/plan_models.py                                     # whole-fleet plan + relative cost
```

Only **Aria** is affected by lite triage — the specialist agents always run on the
model their own role's tier requires.

See also: [How Aria works](HOW-ARIA-WORKS.md) · [How the agents work](HOW-AGENTS-WORK.md) · [MODEL-EXECUTION.md](MODEL-EXECUTION.md)
