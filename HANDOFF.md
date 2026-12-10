# Handoff — Byte City AI Hackathon (HACATHON_RUET)

Last updated: 2026-12-10
Updated by: Freebuff (Phase A)

## Current State
- Status: in-progress
- Active agent: Freebuff
- Current task: Phase A complete — requirement extraction; Phase B (plan) next

## Work Completed
- [x] Read AGENTS.md, AGENTS_BRIEF.md, HANDOFF.md
- [x] Extracted problem statement and rule language (pdftotext -layout; markitdown output flagged as garbled)
- [x] Created REQUIREMENTS_MATRIX.md (endpoints, fields, types, status codes, errors, pipeline, money, holds, verdicts, freeze, OOO/idempotency/concurrency, rules engine, features, scoring, ambiguities, task list 210 min)
- [x] Identified 10 ambiguities with safest interpretations
- [x] Revised Am2 (gap timeout/late copy) to verbatim quotes + strict restatement (no interpretation) per user request

## Work In Progress
- [x] Phase B design — DESIGN.md (PostgreSQL via DATABASE_URL, atomic transactions, bounds table, §9.4 mandatory history)
- [x] Implementation plan — PLAN.md (revised per critical audit)
- [x] Audit report — AUDIT_REPORT.md (4 issues, evidence, architecture, tests, approval checklist)
- [x] Test cases — TEST_CASES.md (Night 0 replay from test.json + edge cases)
- [ ] Stack approval (Python FastAPI + Fly.io/Render paid) — pending team
- [ ] Implementation not started

## Files Changed
- `REQUIREMENTS_MATRIX.md` — new (Phase A extraction)
- `problem.md` — markitdown conversions (garbled; not authoritative)
- `HANDOFF.md` — updated

## Decisions Made
- Treat `pdftotext -layout` output as authoritative over markitdown conversion.
- Time budget: 210 min task plan (≤3h30m), leaving ~95 min buffer in 4h window.
- No implementation code in Phase A (per AGENTS.md §5).

## Blockers / Open Questions
- Am1–Am10 in REQUIREMENTS_MATRIX.md require team confirmation; especially Am2 (late-copy handling) and Am4 (multi-rule decision combination).
- Stack/deployment choice not yet made (Phase B).

## Next Steps (for the next agent)
1. Read AGENTS.md + HANDOFF.md + REQUIREMENTS_MATRIX.md.
2. Phase B: choose simplest reliable stack (Python FastAPI or Node) + deployment (Vercel/Railway/Render) with HTTPS; define module boundaries.
3. Start T1 (scaffold) → T2 (session/OOO) vertical slice; do not add features outside spec.

## Resume Instructions
- `cd D:/Hamim/project/ruet_hacathon_preminary`
- No build commands yet; project not scaffolded.
- Reference: `/tmp/ps.txt`, `/tmp/rl.txt` (faithful PDF text).