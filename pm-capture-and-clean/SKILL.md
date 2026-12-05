---
name: pm-capture-and-clean
description: Capture milestone decisions into ADRs, sync project READMEs, extract debt into todos.md, and verify clean build hygiene. Use when closing a milestone, concluding a sprint turn, preparing a handoff, or running /pm-capture-and-clean.
---

# Project Management Capture & Clean (`pm-capture-and-clean`)

Closeout workflow for feature milestones, sprint cycles, and client deliverables. Preserves architectural memory, prevents documentation drift, and leaves the repository in a clean, deployable state.

## 1. Triggers

Reach for this skill when:
- Concluding a multi-turn feature slice or major refactor.
- Preparing for a client review, PR creation, or agent session compaction.
- The user requests: "capture decisions", "clean up repo", "update READMEs", or `/pm-capture-and-clean`.

## 2. Execution Phases

### Phase 1: Binding Decision Capture
1. **Audit Evidence:** Inspect `git diff HEAD~5..HEAD` (or feature fork base) and conversation context for committed decisions.
2. **Extract Binding Invariants:**
   - **Business & Domain:** Pricing models, quotas, entity limits, policy rules.
   - **Architecture & Technical:** Data schemas, auth schemes, caching contracts, fallback behaviors.
   - **Compliance & Security:** Data retention, privacy constraints, legal/regulatory gates.
   - **UX & Flow:** Form sequences, primary conversions, error fallback states.
3. **Persist Decision Record:**
   - Write to project ADR store: `docs/adr/` or `discovery/decisions/` using [references/decision-template.md](references/decision-template.md).
   - Update the corresponding decision index (`docs/adr/INDEX.md` or `discovery/INDEX.md`).

*Completion Criterion:* Every architectural invariant committed during the milestone is logged with context, approved choice, rejected alternatives, and affected paths.

---

### Phase 2: Documentation Synchronization
1. **Audit Root `README.md`:**
   - Update route map / entrypoints to reflect current project structure.
   - Verify setup scripts, prerequisites, and required environment variables.
   - Ensure documented commands (`npm run dev`, `cargo test`, `pytest`) match actual scripts.
2. **Sync Lifecycle & Engagement Docs:**
   - Update milestone status in `docs/` or `engagement/README.md` (`discovery` → `build` → `review` → `launch`).
   - Cross-link newly created specs, PRDs, and ADRs.

*Completion Criterion:* An onboarding engineer can clone the repository, run documented setup steps without errors, and find all live entrypoints in the root README.

---

### Phase 3: Backlog Extraction & `todos.md`
1. **Audit Unfinished Work:**
   - Grep codebase for `TODO`, `FIXME`, and stubbed functions.
   - Review audit reports, mock data fallbacks, and deferred edge cases.
2. **Structure `todos.md`:**
   Group into ranked tiers:
   - **P1: Critical Path & Integrations** (blocking APIs, payment gateways, core auth).
   - **P2: User Flow & Optimization** (error states, UX polish, conversion fixes).
   - **P3: Non-Functional & Expansion** (scale testing, caching, observability).
   - **P4: Backlog & Exploratory** (future modules, cosmetic improvements).
3. **Format Every Item:** Include concrete checkbox (`[ ]`), target file path, and measurable acceptance criteria.

*Completion Criterion:* Zero undocumented `TODO` comments in touched files; all deferred work is tracked in `todos.md` with file locations and checkboxes.

---

### Phase 4: Repository Hygiene & Verification
1. **Ignored Patterns Audit:**
   - Confirm `.gitignore` has anchored directory paths (e.g. `/coverage/` rather than unanchored `coverage/` to avoid masking valid source paths).
   - Confirm no `.env`, local secrets, or temporary debug logs are staged.
2. **Verification Gate:**
   - Run type checker (`npx tsc --noEmit`, `mypy`, or language equivalent).
   - Run project test/build suite (`npm run build`, `cargo check`, or `pytest`).
3. **Git Cleanliness:**
   - Inspect `git status --porcelain`.
   - Ensure only intentional files remain modified or staged; clear scratch artifacts.

*Completion Criterion:* Zero type errors, test/build command exits 0, and `git status` contains no untracked noise.

---

## 3. Delegation

For large codebases, dispatch parallel research subagents using [references/subagents.json](references/subagents.json):
- **Decisions Auditor:** Audits diffs and produces ADR draft.
- **Backlog Auditor:** Greps debt and formats `todos.md`.
- **Docs Specialist:** Verifies routes and synchronizes READMEs.
