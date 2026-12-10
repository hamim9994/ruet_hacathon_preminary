# Requirement-to-Test Matrix — Night Watch (Preliminary Round)

**Source:** `Problem_Statement.pdf` (PS) and `Rule_Language.pdf` (RL), extracted via `pdftotext -layout` (faithful). `problem.md` produced by markitdown is **garbled** (spaces stripped, `(cid:)` glyphs, JSON split across table cells) — flagged; citations below use section numbers (PS §n / RL §n) which are stable in both PDFs. Please verify any quoted wording against the original PDFs before implementation.

**Scope:** Analysis only. No implementation code.

---

## Extraction plan (≤5 bullets)

1. Read both PDFs in full (via faithful layout text) before extracting; cross-check HTTP-behaviour table with `-raw` (resolved row/column alignment).
2. Extract endpoints, envelope, event types, field types, validation, response, pipeline, money, holds, verdicts, freeze, OOO/idempotency/concurrency, rules engine, features, scoring.
3. Label each requirement Explicit (E) vs Assumption (A); flag ambiguities with safest interpretation.
4. Map every requirement to a test type (happy/error/edge) and owner.
5. Produce a task list (≤210 min total) and update HANDOFF.md.

---

## Part 1 — Endpoints & HTTP contract

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 1.1 | `GET /health` returns `{"status":"ok"}` HTTP 200 | PS §5 | happy | Codex |
| 1.2 | `POST /decide` receives one event JSON, returns one response JSON; all event types use this route | PS §5 | happy | Codex |
| 1.3 | Service reachable at public HTTPS base URL; grader waits ≤90s for first `/health` | PS §5, §12 | edge | Codex |
| 1.4 | Each `/decide` answered within 8s | PS §12 | edge | Codex |
| 1.5 | HTTP 200 valid body → compared field-by-field with expected | PS §5.1 | happy | OpenCode |
| 1.6 | HTTP 400/409 with error body → correct only if expected is that error with same code (§8.4) | PS §5.1 | error | OpenCode |
| 1.7 | HTTP 422 COMPILATION_FAILED → allowed only on SESSION_START/RULES_UPDATE; night goes on (RL §1.8); event's own checks fail | PS §5.1, §8.4 | error | OpenCode |
| 1.8 | Any other status or non-JSON body → every check on that event fails | PS §5.1 | error | OpenCode |
| 1.9 | No response within 8s → timeout; every check fails; event has no money effect | PS §5.1, §12 | edge | OpenCode |
| 1.10 | Server down/unreachable → every check until recovery fails; no reruns | PS §5.1, §12 | edge | OpenCode |

---

## Part 2 — Request envelope & event types

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 2.1 | Envelope fields: `session_id` string, `seq` integer, `type` string, `ts` timestamp, `received_at` timestamp (ignored for logic) | PS §7.2 | happy | Codex |
| 2.2 | Timestamps format `YYYY-MM-DDTHH:MM:SS+06:00`, whole seconds, BD time | PS §7.2 | validation | Codex |
| 2.3 | `ts` strictly increasing with `seq` | PS §7.2 | edge | OpenCode |
| 2.4 | `received_at` never earlier than `ts`; no rule/pipeline uses it | PS §7.2 | edge | Codex |
| 2.5 | Unknown fields may appear; ignore them | PS §7.2 | edge | Codex |
| 2.6 | Event types (16): SESSION_START, SESSION_END, RULES_UPDATE, LOGIN, SIM_SWAP, DEVICE_CHANGE, PASSWORD_RESET, BENEFICIARY_ADD, TRANSFER, MFS_CASHOUT, CARD_TXN, BILL_PAY, SALARY_CREDIT, REMITTANCE_IN, ANALYST_VERDICT | PS §7.3 | validation | Codex |
| 2.7 | Required fields per type (§7.3); `memo` may be absent or null | PS §7.3, §7.4 | validation | Codex |
| 2.8 | A login/SIM swap/device change/password reset/beneficiary add happened at its own ts | PS §7.3 | happy | Codex |

---

## Part 3 — Field types & blocks

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 3.1 | Customer block: id, segment, age_band, account_age_days, last_active_days, avg_monthly_out, home_geo; profile never changes within a night | PS §7.5 | happy | Codex |
| 3.2 | Counterparty block: account_id, bank, name, first_seen (date or null; key required) | PS §7.6 | validation | Codex |
| 3.3 | Beneficiary block: account_id, bank, name | PS §7.6 | validation | Codex |
| 3.4 | Merchant block: id, category, country | PS §7.6 | validation | Codex |
| 3.5 | account_id is A- account of customer; always in config.accounts | PS §7.4 | validation | Codex |
| 3.6 | amount positive integer (Taka) | PS §7.4 | validation | Codex |
| 3.7 | rail enum NPSB/BEFTN/RTGS/INTERNAL; on INTERNAL, counterparty.account_id is another A- account | PS §7.4 | validation | Codex |
| 3.8 | device_id, geo, agent_id, card_id, entry_mode (ONLINE/POS), biller_category, source, source_country, success, old/new device_id, method, ref_seq, verdict (FRAUD/LEGIT) types | PS §7.4 | validation | Codex |
| 3.9 | Session config: night_start, night_end (timestamp), hold_capacity_per_hour (int), gap_timeout_ms (int), accounts [{account_id, customer_id, balance}], rules (ruleset) | PS §7.7 | validation | Codex |

---

## Part 4 — Validation & error codes

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 4.1 | 400 MALFORMED_JSON: body not valid JSON or not JSON object | PS §8.4 | error | Codex |
| 4.2 | 400 MISSING_FIELD: required field absent or null | PS §8.4 | error | Codex |
| 4.3 | 400 INVALID_FIELD: wrong type or impossible value (non-int/non-positive amount, unknown rail, malformed timestamp, etc.) | PS §8.4 | error | Codex |
| 4.4 | 400 UNKNOWN_TYPE: type not an event type | PS §8.4 | error | Codex |
| 4.5 | 400 UNKNOWN_SESSION: no SESSION_START for session_id | PS §8.4 | error | Codex |
| 4.6 | 400 UNKNOWN_ACCOUNT: money event account_id or INTERNAL counterparty.account_id not in config.accounts | PS §8.4 | error | Codex |
| 4.7 | 409 PAYLOAD_MISMATCH: same seq arrives with different payload | PS §8.4 | error | Codex |
| 4.8 | 409 STALE_SEQ: event arrives after night moved past its seq without it | PS §8.4 | error | Codex |
| 4.9 | 422 COMPILATION_FAILED: cannot compile ruleset (SESSION_START/RULES_UPDATE); event still takes its seq's turn | PS §8.4, RL §1.8 | error | Codex |
| 4.10 | Invalid 400 event changes no state, not stored, does not take its seq's turn; grader may later send valid event with that seq | PS §8.4 | edge | OpenCode |
| 4.11 | 422 takes its seq's turn; duplicate gets same 422 | PS §8.4, RL §1.8 | edge | OpenCode |

---

## Part 5 — Response schema

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 5.1 | Valid event → HTTP 200 + JSON: decision, reason_codes, matched_rules, actions, balance_after (money events), facts, explanation (money events) | PS §8.1 | happy | Codex |
| 5.2 | decision enum: APPROVE/HOLD/DECLINE for money-out; APPROVE for money-in; ACK for everything else | PS §8.2 | happy | Codex |
| 5.3 | reason_codes: from matched rules or one system code; `["NONE"]` when nothing to report; order matters | PS §8.2, §8.3 | happy | Codex |
| 5.4 | matched_rules: rule ids in evaluation order; [] if none matched or rules not evaluated | PS §8.2 | happy | Codex |
| 5.5 | actions: [] or one FREEZE action | PS §8.2, §10.2 step6 | happy | Codex |
| 5.6 | balance_after: available balance after event; money events only; omit or null otherwise | PS §8.2 | happy | Codex |
| 5.7 | facts: every feature/built-in fact an enabled matched/evaluated rule reads, with null for missing; no event.* echo, no disabled rules' facts, no unread features; names not in table graded loosely | PS §8.2, RL §1.6 | happy | Codex |
| 5.8 | explanation: required string on every money event; not scored | PS §8.2 | happy | Codex |
| 5.9 | Non-money event response exactly `{"decision":"ACK","reason_codes":["NONE"],"matched_rules":[],"actions":[]}` | PS §8.2 | happy | Codex |
| 5.10 | Enum values exact upper case/underscores; unlisted fields ignored | PS §8.2 | validation | Codex |

---

## Part 6 — Reason codes

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 6.1 | Fraud families: ACCOUNT_TAKEOVER, MULE_ACTIVITY, SOCIAL_ENGINEERING_SCAM, CARD_TESTING, DORMANT_REACTIVATION, NONE | PS §8.3 | happy | Codex |
| 6.2 | System codes: ACCOUNT_FROZEN, INSUFFICIENT_FUNDS, HOLD_CAPACITY_EXCEEDED | PS §8.3 | happy | Codex |

---

## Part 7 — Money mechanics & decision pipeline

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 7.1 | Money in: SALARY_CREDIT, REMITTANCE_IN → credit amount, respond APPROVE ["NONE"], no rules | PS §10.1, §10.2 step1 | happy | Codex |
| 7.2 | Money out: all other amount-carrying types → debit/hold/decline per pipeline | PS §10.1 | happy | Codex |
| 7.3 | Account starts with config.accounts balance; available = credits − debits − holds | PS §10.1 | happy | Codex |
| 7.4 | APPROVE money-out debits amount; HOLD reserves it (lowers available until resolved); DECLINE changes nothing | PS §10.1 | happy | Codex |
| 7.5 | Money in credited even into frozen account | PS §10.1, §10.5 | happy | Codex |
| 7.6 | Approved INTERNAL transfer credits receiving A- account immediately; held one credits receiver only if analyst later LEGIT | PS §10.1 | happy | Codex |
| 7.7 | Pipeline step2: frozen account → DECLINE ["ACCOUNT_FROZEN"], matched_rules [], actions [] | PS §10.2 | happy | Codex |
| 7.8 | Pipeline step3: available < amount → DECLINE ["INSUFFICIENT_FUNDS"] | PS §10.2 | happy | Codex |
| 7.9 | Pipeline step4: evaluate live ruleset | PS §10.2 | happy | Codex |
| 7.10 | Pipeline step5: HOLD + hour capacity used up → APPROVE, reason_codes ["HOLD_CAPACITY_EXCEEDED"], matched_rules unchanged | PS §10.2, §10.3 | happy | Codex |
| 7.11 | Pipeline step6: final DECLINE + any matched DECLINE rule freeze:true → actions [{FREEZE, account_id}], account frozen rest of night | PS §10.2, §10.5 | happy | Codex |
| 7.12 | Pipeline step7: apply money effect, set balance_after, store response under seq | PS §10.2 | happy | Codex |
| 7.13 | Steps 2/3 responses have matched_rules [] and actions []; stored like any other | PS §10.2 | happy | Codex |
| 7.14 | Non-money events skip all pipeline steps | PS §10.2 | happy | Codex |
| 7.15 | Freeze lasts rest of night, cannot be undone; later money-out from frozen account declined at step2; money in unaffected | PS §10.5 | happy | Codex |

---

## Part 8 — HOLD capacity, analyst verdicts, freeze

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 8.1 | Analysts take at most hold_capacity_per_hour holds per hour by Dhaka clock of held event's ts | PS §10.3 | happy | Codex |
| 8.2 | Only final HOLDs use capacity; HOLD→APPROVE at step5 does not | PS §10.3 | happy | Codex |
| 8.3 | Capacity never returns during that hour, even if hold resolved | PS §10.3 | edge | Codex |
| 8.4 | ANALYST_VERDICT on ref_seq: if stored decision HOLD and hold still open → FRAUD releases reserved amount; LEGIT captures (debts) and credits receiver on INTERNAL | PS §10.4 | happy | Codex |
| 8.5 | Verdict in any other case (not HOLD, already resolved, never processed, given up, future, non-money) → no money effect | PS §10.4 | edge | Codex |
| 8.6 | FRAUD verdict on TRANSFER marks payee (counterparty.account_id) as confirmed_fraud for all future transfers to it | PS §10.4 | happy | Codex |
| 8.7 | Repeated verdict changes nothing more | PS §10.4 | edge | Codex |

---

## Part 9 — Session, ordering, idempotency, concurrency, gaps

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 9.1 | Each session_id isolated; nothing carries over between nights | PS §6, §7.2 | happy | Codex |
| 9.2 | seq=1 always SESSION_START; grader sends it alone and waits for ACK before sending rest | PS §6 | happy | Codex |
| 9.3 | seq=N always SESSION_END | PS §6 | happy | Codex |
| 9.4 | Events may arrive out of order; service must place each in right order | PS §6 | happy | Codex |
| 9.5 | Same event may arrive more than once (same seq, same payload); duplicate → exactly the first response for that seq, even if rules changed | PS §6 | idempotency | Codex |
| 9.6 | Duplicate detection: same seq + same payload → replay stored response | PS §6, §8.4 | idempotency | Codex |
| 9.7 | Same seq + different payload → 409 PAYLOAD_MISMATCH | PS §8.4 | error | Codex |
| 9.8 | Event arrives after night moved past its seq without it → 409 STALE_SEQ | PS §8.4 | error | Codex |
| 9.9 | Gap timeout (config.gap_timeout_ms): "1500 ms in every night" (Night 0 value). Spec does not define wait/give-up algorithm. | PS §6.2, §7.7 | edge | Codex |
| 9.10 | "A late copy of a dropped event: arrives at least 4 s after its slot was given up." | PS §6.2 | edge | Codex |
| 9.11 | Rush hour: bursts up to ~30 requests; several nights concurrent | PS §6.2, §12 | edge | Codex |
| 9.12 | SESSION_START alone triggers session creation even if rules fail to compile (night exists with config/accounts, no rules) | PS §8.4, RL §1.8 | edge | Codex |
| 9.13 | After failed SESSION_START, events reaching rule engine use ruleset's default (no rules) | RL §1.8 | edge | Codex |
| 9.14 | After failed RULES_UPDATE, previous ruleset stays in force | RL §1.8 | edge | Codex |

---

## Part 10 — Rules engine

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 10.1 | Ruleset arrives in SESSION_START (config) and as complete replacement in RULES_UPDATE; only version/default/id/priority/enabled JSON; text is English | PS §9, RL §1.2 | happy | Codex |
| 10.2 | Compile text → condition (all/any/not/leaf), outcome (decision/reason/freeze), stop flag | RL §1.1, §1.2 | happy | Codex |
| 10.3 | Ruleset always well-formed (valid values, ≤5 nesting levels); texts follow §1.7 | RL §1.1 | happy | Codex |
| 10.4 | A rule may mention something the keyword table doesn't define → treated as missing fact (not error) | RL §1.1, §1.4 | edge | Codex |
| 10.5 | If cannot compile ruleset → 422 COMPILATION_FAILED; SESSION_START: night exists with config/accounts but no rules; RULES_UPDATE: previous ruleset stays | RL §1.8 | error | Codex |
| 10.6 | Duplicate of failed compile gets same 422 | RL §1.8 | idempotency | Codex |
| 10.7 | Compile counts toward 8s limit | RL §1.8 | edge | OpenCode |
| 10.8 | Evaluate rules in priority order (lower first; ties by id ascending); disabled rules skipped | RL §1.2 | happy | Codex |
| 10.9 | Stop rule that matches → no later rule evaluated | RL §1.2 | happy | Codex |
| 10.10 | Empty `all` is true; empty `any` is false | RL §1.3 | edge | Codex |
| 10.11 | Every condition exactly true/false; no third value; no errors | RL §1.3 | edge | Codex |
| 10.12 | Operators: eq/neq/gt/gte/lt/lte/in/not_in/contains_any/is_missing with strict types (bools not numbers) | RL §1.4 | happy | Codex |
| 10.13 | For all operators except is_missing: leaf false if fact missing/null/type mismatch; `not` turns false→true | RL §1.4 | edge | Codex |
| 10.14 | contains_any: Unicode NFC normalize + lowercase both sides; empty array false; empty-string element matches any present string | RL §1.4 | edge | Codex |
| 10.15 | in/not_in: empty array → in false, not_in true; type mismatch never equals | RL §1.4 | edge | Codex |
| 10.16 | Numbers may exceed 32 bits; use arbitrary precision | RL §1.4 | edge | Codex |
| 10.17 | Rule engine sees full history including events before RULES_UPDATE; decisions never change | RL §1.6 item2 | happy | Codex |
| 10.18 | Rules only use keywords from table; anything else missing | RL §1.6 item5 | edge | Codex |

---

## Part 11 — Features & facts

| # | Requirement | Source | Test type | Owner |
|---|---|---|---|---|
| 11.1 | History = every valid, non-duplicate event already processed this night, in seq order, whatever decision | RL §1.6 item1 | happy | Codex |
| 11.2 | Feature counts only past events with same value at feature's key; if current event lacks key value → feature missing | RL §1.6 item3 | edge | Codex |
| 11.3 | Window "in the W minutes before this event (both ends included)" = ts in [t-W, t]; minutes since = whole minutes floored | RL §1.6 item4 | happy | Codex |
| 11.4 | Features computed only for events reaching rule engine (step4) | RL §1.6 item6 | happy | Codex |
| 11.5 | Current event counts only where table says "current event also counts" | RL §2 features | edge | Codex |
| 11.6 | f.* values: counts/sums/maxs/mins-since etc. per keyword table (N windows) | RL §2 | happy | Codex |
| 11.7 | Built-in facts: account.balance, txn.hour, txn.geo_is_home, txn.amount_pct_of_monthly_avg, counterparty.is_new, counterparty.first_seen_days, counterparty.confirmed_fraud, counterparty.mins_since_beneficiary_add | RL §1.5, §2 | happy | Codex |
| 11.8 | Event fields via `event.<path>`; absent/null → missing; empty string present; no array indexing | RL §1.5 | happy | Codex |
| 11.9 | counterparty.first_seen_days = calendar days (Dhaka) between first_seen date and event date; missing if first_seen null | RL §2 | edge | Codex |
| 11.10 | counterparty.mins_since_beneficiary_add = full minutes since last beneficiary add with matching account_id; missing if never | RL §2 | edge | Codex |
| 11.11 | Facts echo: every feature/built-in fact an enabled evaluated rule reads, computed for this event, null for missing; no event.* echo, no disabled/unread facts | PS §8.2, RL §1.6 | happy | Codex |

---

## Part 12 — Scoring dimensions (coverage targets)

| Dimension | Marks | Focus |
|---|---|---|
| Facts & features | 18 | §11 |
| Rule engine | 14 | §10 |
| Concurrency | 12 | §9.11, locks |
| Out-of-order handling | 12 | §9.4, §9.9-9.10 |
| Consequences (Taka) | 12 | §7, §8, fraud nights |
| Ledger | 10 | §7.3-7.6 |
| Idempotency | 9 | §9.5-9.8 |
| Validation | 7 | §4 |
| Isolation | 6 | §9.1 |

---

## Ambiguities (flagged)

| # | Clause | Conflict | Recommended safest interpretation (why) |
|---|---|---|---|
| Am1 | PS §5.1 HTTP behaviour table (layout-garbled in PDF) | Row/column alignment ambiguous in conversion | Resolved via `pdftotext -raw`: 400/409 correct only if expected is that error; 422 = compilation failed (SESSION_START/RULES_UPDATE only); any other status/non-JSON = all checks fail; 8s timeout = no money effect; server down = until recovery. **Verify against original PDF.** |
| Am2 | PS §6.2 ("Gap timeout (config.gap_timeout_ms): 1500 ms in every night"; "A late copy of a dropped event: arrives at least 4 s after its slot was given up"; "Stagger inside an out-of-order wave: at most 100 ms"; "Rush hour size: up to about 30 requests") + §6 ("The events of a night may not reach you in the order they happened.") + §8.4 (STALE_SEQ: "An event arrives after the night has already moved past its seq without it.") | The spec provides a configurable gap timeout and states a late copy arrives at least 4 s after its slot was given up, but defines no wait/give-up/late-copy processing algorithm. Restated strictly: a `gap_timeout_ms` (1500 ms in Night 0) exists; a late copy of a dropped event arrives at least 4 s after its slot was given up; STALE_SEQ applies when an event arrives after the night moved past its seq without it. No algorithm is specified. (No interpretation added.) |
| Am3 | PS §6 concurrency | Ordering among concurrent requests for different seqs not specified | Serialize all `/decide` per session with a lock; process in arrival order but apply seq-order placement via the OOO buffer; duplicates return stored response. Safest because balances must not race; matches "many requests same account same moment". |
| Am4 | RL §1.2 rule evaluation | Whether multiple non-stop rules that match combine, and which decision wins, unspecified (stop only halts later rules) | Iterate rules in priority order; for each enabled rule, if condition true, append id to matched_rules, append reason to reason_codes, set decision/outcome (later overrides), apply freeze if DECLINE+freeze; halt if stop. This collects all matched until stop and lets higher-numbered (lower priority) non-stop rules refine. Safest for facts echo because stop affects which rules' facts are read. **Assumption — flag for verification.** |
| Am5 | PS §10.4 analyst verdict ref_seq | Verdict may reference an event not yet processed / given up / future | Only resolve if stored decision is HOLD and hold still open; otherwise no money effect (per spec list). For INTERNAL LEGIT, credit receiver at verdict time. Safest per explicit "in every other case no money effect". |
| Am6 | PS §10.3 hold capacity hour | "by the Dhaka clock, in which the held events happened" — hour bucket boundary | Bucket by `ts` hour in Asia/Dhaka (0-23); capacity per (session, hour). Final HOLDs only. Safest: use event ts, not received_at. |
| Am7 | RL §2 counterparty.first_seen_days | "how many days ago, counted on a calendar in Dhaka" | Calendar date difference (event date − first_seen date) in whole days. If first_seen null → missing. |
| Am8 | PS §7.2 ts strictly increasing with seq | Whether grader ever violates (it says strictly increasing) | Trust input; if violated, treat as INVALID_FIELD? Safer to not re-validate beyond format; flag. |
| Am9 | RL §1.4 contains_any normalization | NFC + lowercase both sides; locale of lowercasing unspecified | Use Python `unicodedata.normalize('NFC', s).casefold()`? Spec says "lower-casing"; use `.lower()` after NFC to match spec wording; flag if tests use casefold-only differences. Safest per literal wording: NFC then `.lower()`. |
| Am10 | Buffer memory (AGENTS.md §3) | Requirement for bounded context buffer | Preliminary has no AI/context feature; N/A. If any in-memory buffer added (e.g., OOO waiters), cap and evict oldest. |

---

## Task list (time estimates, total = 210 min)

| # | Task | Owner | Est (min) | Acceptance |
|---|---|---|---|---|
| T1 | Scaffold HTTP service: `/health`, `/decide` skeleton, JSON parse, project layout | Codex | 15 | Endpoints respond; `/health` 200 `{"status":"ok"}` |
| T2 | Session state + OOO ordering buffer + gap timeout + idempotency/duplicate handling | Codex | 35 | Night 0 seq order reproduced; duplicates replay |
| T3 | Validation layer: all 400/409/422 codes with correct precedence | Codex | 20 | Each invalid Night-0-style case returns right code |
| T4 | Money ledger + decision pipeline + holds/capacity + verdicts + freeze | Codex | 35 | Night 0 expected responses match |
| T5 | Rules compiler (English → condition tree) + evaluator | Codex | 35 | R-1/R-2 compile to shown trees; decisions match |
| T6 | Feature computation engine (all f.* + built-ins) | Codex | 25 | Facts match Night 0 |
| T7 | Facts echo + response shaping (incl. explanation) | Codex | 10 | Response fields exact |
| T8 | Concurrency control (per-session + per-account locks) | Codex | 10 | No lost updates under 30-request burst |
| T9 | Tests: Night 0 replay + edge/error cases | OpenCode | 15 | All Night 0 deliveries match |
| T10 | Deploy (HTTPS) + verify `/health` + record commit hash | Codex | 10 | Public URL live, commit hash recorded |
| | **Total** | | **210** | |

---

## Notes

- No implementation code written in Phase A (per AGENTS.md §5).
- `problem.md` (markitdown output) is garbled; do not treat as authoritative for wording. Use original PDFs / `pdftotext -layout`.
- Next phase (B/C): plan stack + implement vertical slice starting T1.