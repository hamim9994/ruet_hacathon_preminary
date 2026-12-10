# Audit Report — Night Watch API (Four Unresolved Issues)

**Sources (primary authority):** `Problem_Statement.pdf` (PS), `Rule_Language.pdf` (RL), plus `DESIGN.md`, `REQUIREMENTS_MATRIX.md`, `PLAN.md`.

**Scope:** Analysis and documentation only. No application code modified.

---

## A. Evidence Report

| Issue | Official evidence | Conclusion | Remaining ambiguity |
|---|---|---|---|
| 1. Multiple rule decision combination | RL §1.2: "priority: Lower is evaluated first. Ties are broken by id in ascending code-point order." (p.4). RL §1.2: "enabled: false: the rule is skipped completely." (p.4). RL §1.2: "stop: If this rule matches, no later rule is evaluated. A stop rule that does not match has no effect. Always said." (p.4). RL §1.3: "`{\"all\": [c1, c2, ...]}` Every child is true. An empty all is true." / "`{\"any\": [c1, c2, ...]}` At least one child is true. An empty any is false." (p.4). PS §8.2: "matched_rules: Rule ids in evaluation order. [] if no rule matched or rules were not evaluated." (p.11). PS §8.2: "reason_codes: From the matched rules, or one system code from the pipeline." (p.11). RL §1.2: "default: {decision, reason} used when no rule matches." (p.4). | Rules are evaluated in priority order (ties by id). Disabled rules skipped. `stop` halts later evaluation only when the rule matches. `matched_rules` lists matched rule ids in evaluation order; `reason_codes` come from matched rules. Default applies only when no rule matches. | **UNSPECIFIED:** The documents do not state how conflicting decisions from multiple matching rules are combined (e.g., first vs last vs all). Only evaluation order and stop behavior are defined. |
| 2. HTTP 422 & historical feature inclusion | PS §8.4: "An invalid event (400) changes no state, is not stored, and does not take its seq's turn... A 422 is different: it does take its seq's turn (Rule Language §1.8)." (p.12). RL §1.8: "Failure. If you cannot compile a ruleset, answer 422 {\"error\":\"COMPILATION_FAILED\"}. The event still takes its seq's turn, and a duplicate of it gets the same 422." (p.9). RL §1.8: "After a failed SESSION_START the night exists with its config and accounts but no rules: every event that reaches the rule engine gets the ruleset's default." (p.9). RL §1.8: "After a failed RULES_UPDATE the previous ruleset stays in force." (p.9). RL §1.6 item 1: "History is every valid, non-duplicate event already processed in this night, in seq order, whatever decision it got. Events you never processed (lost, invalid, duplicates) are not in it." (p.6). | 400 consumes no seq and is not stored/history. 422 consumes seq and is stored (duplicate gets same 422). Failed START keeps night+config/accounts with default behavior; failed UPDATE keeps previous ruleset. History definition excludes lost/invalid/duplicate events. | **UNSPECIFIED/PARTIAL:** Whether a 422 event is "processed" for history purposes is not stated explicitly; however, 422 takes its seq's turn. It has no feature-count impact because features count event types such as TRANSFER/LOGIN, not SESSION_START/RULES_UPDATE. |
| 3. Pending OOO events & restart recovery | PS §6: "The events of a night may not reach you in the order they happened." (p.7). PS §6: "The same event may reach you more than once (same seq, same payload). Answer a duplicate with exactly the response you gave that seq the first time, even if the rules have changed since." (p.7). PS §6.2: "Gap timeout (config.gap_timeout_ms): 1500 ms in every night" (p.7). PS §6.2: "Stagger inside an out-of-order wave: at most 100 ms" (p.7). PS §6.2: "A late copy of a dropped event: arrives at least 4 s after its slot was given up" (p.7). PS §6.2: "Rush hour size: up to about 30 requests" (p.7). PS §8.4: STALE_SEQ when "An event arrives after the night has already moved past its seq without it." (p.12). | Grader sends events out of order, with duplicates, late copies, gaps. Gap timeout and late-copy timing are specified. STALE_SEQ applies after a slot is abandoned. | **UNSPECIFIED:** Restart recovery of pending/buffered events, persistence of pending state, and exact wait/give-up algorithm are not defined. These are engineering decisions, not official behavior. |
| 4. Postgres transactions & concurrency | (No official concurrency/transaction spec; PS §12 only requires service stays up for 48h evaluation window.) | Engineering requirement: prevent partial state and races. Spec does not mandate locking/DB. | **ENGINEERING DECISION:** All locking/transaction design is implementation choice, not official requirement. |

---

## B. Corrected Architecture

### Rule evaluation
- Evaluate enabled rules in priority order; ties broken by id ascending (RL §1.2).
- Skip disabled rules entirely.
- Apply `stop` only when a rule matches; then do not evaluate later rules.
- `matched_rules` = matched rule ids in evaluation order (PS §8.2).
- `reason_codes` from matched rules (PS §8.2).
- Default applies when no rule matches (RL §1.2).
- **Ambiguity:** conflicting decisions among multiple matching rules are not specified. Implement `evaluate_rules(rules, facts, default)` in isolation and unit-test; if multiple match, apply outcomes in evaluation order (last matched sets final decision) only as an **engineering decision**, clearly labeled. Do not present this as official.

### Event history
- History = every valid, non-duplicate event already processed, in seq order, whatever decision (RL §1.6 item 1).
- Exclude lost/invalid/duplicate events.
- History survives RULES_UPDATE (RL §1.6 item 2).
- Features computed on demand from history; only features referenced by enabled rules (RL §1.6 item 5/6).
- Current-event inclusion/exclusion per feature definition (RL §2).

### Sequence management
- Valid 400: no state, not stored, does not take seq turn (PS §8.4).
- 422: takes seq turn; duplicate gets same 422 (PS §8.4, RL §1.8).
- Abandoned slot: late arrival → 409 STALE_SEQ (PS §8.4).
- Duplicate: same seq+same payload → replay original (PS §6).
- Payload mismatch: 409 PAYLOAD_MISMATCH (PS §8.4).

### Pending event recovery (engineering)
- Proposed states: RECEIVED/PENDING → PROCESSING → PROCESSED or ABANDONED.
- Persist pending events and seq cursor in Postgres; restore on startup; reprocess or mark abandoned based on gap timeout.
- Distinguish pending vs processed vs abandoned via a status column.
- **Official vs engineering:** grader behavior (OOO, duplicates, late copies, gap timeout) is official; restart recovery of pending events is engineering.

### PostgreSQL transactions & concurrency
- One Uvicorn worker; per-session lock for in-memory state; DB transactions for atomicity.
- Atomic transaction for: balance changes, hold create/resolve, freeze, receiver credit, verdicts, history insert, response store, idempotency record, seq cursor.
- Idempotency enforced by unique constraint `(session_id, seq)`.
- INTERNAL transfers: lock accounts in consistent order (by account_id) to avoid deadlock, or use a single transaction with row-level locks.
- Row-level locks (`SELECT ... FOR UPDATE`) on account rows for balance updates.
- Crash during transaction: rollback; recovery from committed state only.

---

## C. Updated Implementation Plan (affected portions only)

1. **Rule engine:** Do not code multi-rule combination until `evaluate_rules` semantics are resolved (see ambiguity above). Implement isolated function + unit tests.
2. **History:** Persist processed-event history in Postgres (mandatory for feature recomputation). Do not evict within a night; clear only at redeploy.
3. **Sequence state:** Persist seq cursor + pending/abandoned status for restart recovery (engineering).
4. **Persistence:** Configurable `DATABASE_URL`; atomic transactions; unique idempotency constraint.
5. **Concurrency:** Per-session lock from foundation; DB-level safeguards for cross-process safety.
6. **Validation:** 400 no seq consume; 422 seq consume; no ruleset JSON schema validation.

---

## D. Updated Test Cases (for the four issues)

Each test: input → expected HTTP status → expected response → DB changes → history changes → seq changes.

1. **Multiple matching rules (no stop):** two rules match same event → expect matched_rules contains both ids in order; reason_codes from both; final decision per engineering rule (last matched) — flag as assumption.
2. **Stop rule matches:** first matching rule has stop=true → later rule not evaluated; matched_rules contains only first.
3. **Equal priority:** two rules same priority → tie-break by id ascending; verify order.
4. **Disabled rule:** disabled rule with matching condition → not in matched_rules; no facts from it.
5. **No match:** no rule matches → default decision/reason; matched_rules [].
6. **Empty all/any:** empty all → true; empty any → false.
7. **HTTP 400 invalid:** missing field → 400; no DB changes; no history; seq not consumed; later valid same seq processes normally.
8. **SESSION_START 422:** bad English rule → 422; seq consumed; duplicate returns same 422; night exists with config/accounts, no rules; subsequent money events use default.
9. **RULES_UPDATE 422:** bad English → 422; seq consumed; previous ruleset remains.
10. **Valid event history:** declined/hold/approved events all appear in history; features count them.
11. **OOO arrival:** seq 3 before seq 2 → buffer; after seq 2 arrives, process in order.
12. **Duplicate same payload:** replay exact original response.
13. **Duplicate different payload:** 409 PAYLOAD_MISMATCH.
14. **Abandoned slot late:** 409 STALE_SEQ; no processing/history/effect.
15. **Late copy after give-up:** arrives ≥4s after slot given up → 409 STALE_SEQ (per correction).
16. **Restart with unresolved hold:** hold state restored; balance reserved.
17. **Restart with frozen account:** freeze persists.
18. **Restart with idempotency:** duplicate after restart replays stored response.
19. **Restart with abandoned slot:** late arrival still STALE_SEQ.
20. **Concurrent same seq:** two simultaneous requests → one processes, other replays or waits; no duplicate financial effect.
21. **INTERNAL transfer concurrency:** two accounts locked in order; no deadlock.
22. **Crash during transaction:** rollback; no partial state.

---

## E. Final Approval Checklist

| Issue | Classification |
|---|---|
| 1. Multiple rule decision combination | **UNSPECIFIED** — official docs define order/stop/matched_rules but not conflicting-decision combination. Engineering decision required and labeled. |
| 2. HTTP 422 & history inclusion | **PARTIALLY RESOLVED** — 422 seq consumption and failure behavior officially specified; history inclusion of 422 events is UNSPECIFIED (no feature impact for START/UPDATE types). |
| 3. Pending OOO & restart recovery | **UNSPECIFIED** — OOO/duplicate/late-copy/gap timeout officially specified; restart recovery of pending events is engineering decision. |
| 4. Postgres transactions & concurrency | **ENGINEERING DECISION** — not specified; recommended safeguards documented. |

**Conclusion:** Issues 1 and 3 contain unspecified behaviors that must be reported as ambiguities, not resolved by assumption. Issue 2 mostly resolved with one unspecified sub-point. Issue 4 is purely engineering. No application code modified.