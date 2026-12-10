# Implementation Plan — Night Watch API (corrected per audit)

**Basis:** Problem_Statement.pdf, Rule_Language.pdf, DESIGN.md, REQUIREMENTS_MATRIX.md, critical audit instructions.

**Non-negotiables:** official PDFs override old assumptions; no LLM for rule compilation; exact grader compatibility; report ambiguities instead of inventing.

## Stack
- Python 3.12, FastAPI, uvicorn (single process, one worker)
- PostgreSQL (Render managed), via `DATABASE_URL`; write-through + atomic transactions
- No external services; deterministic English rule parser (RL §1.7)

## Late event handling (corrected)
- Abandoned slot (seq already passed without it) → HTTP 409 `STALE_SEQ`; never process, never financial effect, never history; persist enough seq metadata to recognize abandoned slots across restart.
- Idempotency cases (distinct): same seq+same payload → replay original; same seq+different payload → 409 `PAYLOAD_MISMATCH`; abandoned slot → 409 `STALE_SEQ`; HTTP 400 invalid → do not consume seq; HTTP 422 compile failure → consume seq.
- Never confuse missing/duplicate/stale.

## Rule combination (unverified — must audit spec first)
- Do NOT assume last-match-wins. Inspect RL §1.2/§1.3 exact semantics before coding.
- Isolate in `evaluate_rules(rules, facts, default)`; unit test: no match, one match, multiple match, matched_rules list, which rule decides, stop behavior, equal-priority tie-break (by id), disabled ignored, empty all/any.
- If spec unclear, report ambiguity; do not invent.

## Event history & features (corrected)
- History = every valid, non-duplicate event already processed, in seq order, regardless of APPROVE/HOLD/DECLINE.
- Exclude HTTP 400 events; exclude abandoned/unprocessed; survive RULES_UPDATE.
- Per-feature current-event inclusion/exclusion per keyword table (not universal).
- `feature_engine.build(event=current, history=session.history, required_keywords=active_ruleset.required_keywords)` computes only referenced features; handles windows, missing values, nulls.
- `facts` = exactly facts read by enabled evaluated rules; null for missing; no extras.
- If history fails to load, features must raise (not return wrong values).

## Atomic persistence (corrected)
- Single PostgreSQL transaction commits together: balance changes, hold create/resolve, freeze, receiver credit, event history, response, idempotency record, seq cursor/processing metadata.
- Roll back all on failure.
- Connection via `DATABASE_URL` (Render provides); do not hardcode credentials.
- Startup recovery restores: unresolved holds, frozen accounts, ruleset state, history, idempotency records, abandoned seq info.

## Concurrency (from start, not late)
- One Uvicorn worker; per-session lock; per-session event buffer; seq cursor; idempotency backed by PostgreSQL; atomic transactions.
- Do not add per-account locks unless needed; if added, acquire safely for INTERNAL (two accounts) to avoid deadlock.
- Never hold session lock across entire gap timeout if it blocks incoming requests from filling missing slot; allow receiving out-of-order events while waiting.
- Test multi-session and intra-session concurrency.

## Validation & sequence consumption (corrected)
- HTTP 400: no state changes, no history, do not consume seq, not saved as processed.
- HTTP 422 (compile failure): consume seq; apply spec behavior; not treated as 400.
- Ruleset JSON schemas guaranteed well-formed (RL); do not validate them; compile only English text on SESSION_START/RULES_UPDATE.
- Compilation lifecycle: compile on START/UPDATE; on START failure night+config/accounts still created, no active ruleset, default behavior for rule-engine events; on UPDATE failure retain previous ruleset (never replace with partial).

## Money pipeline (exact order)
1. Incoming money → credit, APPROVE ["NONE"], no rules.
2. Frozen account → DECLINE ["ACCOUNT_FROZEN"].
3. Insufficient funds → DECLINE ["INSUFFICIENT_FUNDS"].
4. Evaluate active ruleset.
5. HOLD + hour capacity exhausted → APPROVE, reason_codes ["HOLD_CAPACITY_EXCEEDED"], matched_rules unchanged; no capacity consumed.
6. Final DECLINE + matched DECLINE rule freeze:true → FREEZE action, freeze account.
7. Apply money effect; save balance_after + response.
- Approved outgoing debits; HOLD reserves; DECLINE no change; INTERNAL approved credits receiver immediately; INTERNAL held credits receiver only after later LEGIT.
- Only final HOLDs consume capacity; converting to APPROVE does not; resolving hold does not restore capacity.

## Analyst verdicts
- If referenced event was HOLD and still open: FRAUD releases reserved; LEGIT captures debit; INTERNAL + LEGIT credits receiver.
- Repeated verdicts no re-effect; FRAUD on TRANSFER marks payee confirmed_fraud for future transfers; verdicts on non-held events no effect.
- Preserve hold/verdict state across restart.

## Build order (dependency-aware)
Phase 1 — Foundation: FastAPI app, models, /health /decide, validation, PostgreSQL schema, session create+recovery, seq buffering+cursor, idempotency.
Phase 2 — Banking: accounts/balances, in/out money, holds+capacity, freeze, verdicts, atomic persistence.
Phase 3 — Rule engine: deterministic parser, AST, operators, priority/matching, stop, built-in facts, historical features, RULES_UPDATE.
Phase 4 — Integration: response formatting, exact facts echo, Night 0 replay, OOO, duplicates/stale, restart recovery, concurrency tests.

## Test checklist (from audit)
1. Every HTTP error code. 2. Missing/invalid fields. 3. Invalid JSON. 4. Duplicate identical payload. 5. Duplicate different payload. 6. Abandoned seq late. 7. OOO arrival. 8. Invalid event not consuming seq. 9. Compile failure consuming seq. 10. Multiple matching rules. 11. Priority + tie-break. 12. Disabled rules. 13. Stop behavior. 14. Empty all/any. 15. Every operator. 16. Missing facts + type mismatch. 17. Current-event include/exclude. 18. APPROVE/HOLD/DECLINE. 19. Hold capacity exhaustion. 20. Freeze. 21. FRAUD/LEGIT. 22. Repeated verdict. 23. INTERNAL transfer. 24. Multi-session concurrency. 25. Restart unresolved holds. 26. Restart frozen. 27. Restart idempotency. 28. Restart abandoned slots.

## Rule-combination ambiguity (flagged)
- Audit requires verifying exact semantics from RL before implementing; current spec wording does not clearly state whether multiple matching rules all contribute decision or first/last wins. Must resolve by quoting RL verbatim; if unclear, report ambiguity. Do not invent.

## Definition of done (pre-deploy)
- Night 0 replay: 100% match (status + body).
- All validation codes covered by tests.
- /health returns 200 locally.
- No unrequested features.