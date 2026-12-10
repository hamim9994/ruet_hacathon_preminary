# Design — Night Watch API (Phase B)

**Status:** Design only. No implementation code.

## 1. File/folder layout (≤10 files)

```
.
├── main.py          # FastAPI app: /health, /decide; request dispatch
├── models.py        # Pydantic/dataclass schemas (request/response, rules AST)
├── config.py        # Constants (timeouts, limits, Dhaka tz)
├── validator.py     # Boundary validation → (status, error code)
├── state.py         # Per-session state, locks, OOO buffer, idempotency store (+ SQLite write-through)
├── ledger.py        # Money mechanics + decision pipeline + holds/verdicts/freeze
├── rules.py         # Rule compiler (English → AST) + evaluator
├── features.py      # Feature/built-in-fact computation from history
├── response.py      # Response shaping + facts echo + explanation
└── requirements.txt # Pinned deps
```

## 2. Architecture (one paragraph)

A single long-running FastAPI/uvicorn process holds all state in memory keyed by `session_id`; an `asyncio.Lock` per session serializes `/decide` so balances and history never race, while per-account locks guard debits. Each request is validated at the boundary, then either replayed from the idempotency store (same `seq`+payload), rejected as `PAYLOAD_MISMATCH`/`STALE_SEQ`, or placed into an out-of-order buffer that waits up to `gap_timeout_ms` for missing seqs before giving up. Money events run the fixed 7-step pipeline against the live ruleset, which is compiled from English into an AST on `SESSION_START`/`RULES_UPDATE`; features are computed on demand from the processed-event history, which is persisted (see §9.4), in seq order. Responses are stored under their `seq` for replay. State is hot in memory with write-through persistence to PostgreSQL (Render managed) via `DATABASE_URL` (see §5, §9). Concurrency control (per-session lock, seq buffer) is part of state management from the start, not a later hardening step. Gap-timeout waits never hold the session lock in a way that blocks incoming requests from filling a missing slot.

## 3. Error response shape (exact, reused everywhere)

```json
{"error": "<CODE>"}
```

- HTTP status 400, 409, or 422 per PS §8.4; body is exactly `{"error": "<CODE>"}`.
- No extra fields, no message text. Codes: `MALFORMED_JSON`, `MISSING_FIELD`, `INVALID_FIELD`, `UNKNOWN_TYPE`, `UNKNOWN_SESSION`, `UNKNOWN_ACCOUNT`, `PAYLOAD_MISMATCH`, `STALE_SEQ`, `COMPILATION_FAILED`.

## 4. Validation table (Field | Rule | Status | Code)

| Field / input | Rule | Status | Code |
|---|---|---|---|
| request body | Must be valid JSON object | 400 | MALFORMED_JSON |
| envelope.session_id | Required, string, non-null | 400 | MISSING_FIELD / INVALID_FIELD |
| envelope.seq | Required, integer | 400 | MISSING_FIELD / INVALID_FIELD |
| envelope.type | Required, one of event types | 400 | UNKNOWN_TYPE |
| envelope.ts | Required, `YYYY-MM-DDTHH:MM:SS+06:00` | 400 | INVALID_FIELD |
| envelope.received_at | Required, same format (ignored for logic) | 400 | INVALID_FIELD |
| session_id | Must have had SESSION_START | 400 | UNKNOWN_SESSION |
| money event account_id | Must be in config.accounts | 400 | UNKNOWN_ACCOUNT |
| INTERNAL transfer counterparty.account_id | Must be in config.accounts | 400 | UNKNOWN_ACCOUNT |
| account_id (when present) | Required, string | 400 | MISSING_FIELD/INVALID_FIELD |
| amount | Required, positive integer | 400 | MISSING_FIELD/INVALID_FIELD |
| rail | Required, one of NPSB/BEFTN/RTGS/INTERNAL | 400 | INVALID_FIELD |
| customer block | Required object with all listed fields; types per §7.5 | 400 | MISSING_FIELD/INVALID_FIELD |
| counterparty.first_seen | Required key, value date or null | 400 | MISSING_FIELD/INVALID_FIELD |
| config (SESSION_START) | Required object with night_start, night_end, hold_capacity_per_hour, gap_timeout_ms, accounts, rules | 400 | MISSING_FIELD/INVALID_FIELD |
| ruleset (SESSION_START/RULES_UPDATE) | Valid JSON shape; compile failure → 422, not 400 | 422 | COMPILATION_FAILED |
| memo | Optional; absent or null allowed; if present must be string | 400 | INVALID_FIELD |
| entry_mode | Required on CARD_TXN; ONLINE or POS | 400 | INVALID_FIELD |
| success | Required on LOGIN; boolean | 400 | INVALID_FIELD |
| verdict | Required on ANALYST_VERDICT; FRAUD or LEGIT | 400 | INVALID_FIELD |
| ref_seq | Required on ANALYST_VERDICT; integer | 400 | INVALID_FIELD |
| same seq, different payload | — | 409 | PAYLOAD_MISMATCH |
| seq already passed without it | — | 409 | STALE_SEQ |
| unknown fields | Ignored (no error) | — | — |

Validation order (first failure wins): JSON parse → object → required fields/presence → types/values → type known → session exists → account validity → (compile at rule step).

## 5. Deploy target + why

- **Target:** Render Web Service (Python 3.12, one worker/process) + Render managed PostgreSQL. HTTPS provided by Render. No persistent disk required.
- **Why:** the service is stateful (in-memory per-session state, locks, OOO buffers, idempotency store). Serverless (Vercel/Lambda) would lose state between requests and break isolation/correctness. A single long-running process preserves the hot path in memory; the persistent volume backs it so a host restart does not wipe sessions. The platform's HTTPS endpoint satisfies the grader and the 90-second readiness window.
- **Persistence (write-through):** `session_state` and `idempotency_store` are kept in memory as the hot path, but every mutation is written through to PostgreSQL via `DATABASE_URL` (synchronously, or with a short debounce) **before** the response is returned. On startup the process connects to Postgres and loads persisted sessions/idempotency into memory before serving. Connection string comes from `DATABASE_URL` env var (Render provides it); do not hardcode credentials.
- **Spec justification:** the problem statement is silent on restart survival (PS §12 only requires the service to "stay up for the whole 48-hour evaluation window"). Persistence is therefore an **engineering requirement: survive host restart during the 48-hour evaluation**, not a spec requirement. If persistence is omitted, a restart zeroes all state and every subsequent event for in-flight nights returns `UNKNOWN_SESSION`/`STALE_SEQ`.
- **Why Postgres (user choice):** Render managed Postgres survives web-service restarts and redeploys; simpler than persistent disks and matches Render deployment.

## 6. Notes / conflicts with problem.md

- No design choice renames or adds required fields; response shape matches PS §8 exactly.
- Database introduced only for restart survival (engineering requirement), not because the spec requires persistence. State remains in-memory as hot path.
- Buffer memory (AGENTS.md §3): any in-memory buffer (OOO waiters, history) is bounded and evicts oldest; documented in implementation phase.
- Rule combination semantics (whether multiple matching rules all contribute to the decision) is NOT assumed; `evaluate_rules(rules, facts, default)` must be isolated and unit-tested per audit §2 before coding. If the spec does not establish the behavior, report the ambiguity.

## 8. Bounds / buffer memory (AGENTS.md §3)

| Buffer | Cap | Eviction |
|---|---|---|
| Processed-event history (per session) | All processed events of the night (bounded by night length N) | Persisted for the 48h evaluation window; not evicted at session teardown. Cleared only at process redeploy after evaluation ends. |
| Idempotency store (per session) | One entry per processed seq (bounded by N) | Cleared at session teardown |
| OOO pending buffer (per session) | Pending out-of-order events awaiting a missing seq | Given up after `gap_timeout_ms`; then dropped |
| Confirmed-fraud payee set (per session) | Unbounded but small (≤ distinct payees) | Cleared at session teardown |
| General context buffer (if any) | Bounded max size | Evict oldest entries |

## 9. Persistence recovery

1. **What survives a restart:** `session_state` (per-session config, accounts/balances, holds, freezes, processed-event history (persisted, see §9.4), ruleset, last processed seq) and `idempotency_store` (seq → stored response + payload hash), persisted via write-through to PostgreSQL (`DATABASE_URL`).
2. **What is recomputed:** features are computed on demand from persisted processed-event history (mandatory per §9.4). History is always persisted; there is no non-persisted mode.
3. **Startup sequence:** connect to PostgreSQL via `DATABASE_URL` → load persisted sessions and idempotency entries into in-memory maps → rebuild derived structures (locks are fresh, not persisted) → begin serving `/health` and `/decide`. No request is served until load completes.

### Transaction boundary (atomicity)

Related state changes must commit in a single PostgreSQL transaction: balance changes, hold create/resolve, freeze, receiver credit, event history, response, idempotency record, seq cursor/processing metadata. On failure, roll back all. Do not split these across separate commits.

### 9.4 History persistence (mandatory)

1. **`processed_events` table schema (PostgreSQL):** `seq BIGINT PRIMARY KEY, session_id TEXT NOT NULL, event_type TEXT NOT NULL, payload_json JSONB NOT NULL, response_json JSONB NOT NULL, ts TIMESTAMPTZ NOT NULL`.
2. **Write in the same SQLite transaction as `idempotency_store`** — history append and idempotency insert/update commit together or not at all.
3. **Startup: load in seq order, rebuild in-memory history** — read `processed_events` ordered by `seq`, reconstruct the per-session history list and derived state before serving.
4. **Dedup: skip append if `seq` exists in `idempotency_store`** — a duplicate delivery must not create a second history row.
5. **Failure mode: if history fails to load, `features.py` must raise** — never return computed/default values; a missing or corrupt history is a hard error, not a silent wrong answer.
6. **History added to §8 bounds table** (cap = all processed events of the night; persisted for the 48h evaluation window, not evicted at session teardown; cleared only at process redeploy after evaluation ends).

Note: the in-memory history list may be cleared at session teardown to free RAM, but the PostgreSQL rows persist and are reloaded on restart.