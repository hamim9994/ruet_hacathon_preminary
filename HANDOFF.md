# Handoff — Byte City AI Hackathon (HACATHON_RUET)

Last updated: 2026-12-10 ~20:15 local (deadline 22:00)
Updated by: OpenCode (implementation owner)

## Current State
- Status: complete (Phase A–E done); all logical errors fixed; ready for submission
- Active agent: OpenCode
- Public HTTPS deploy: not yet done — needs Render blueprint deploy from `hamim9994/ruet_hacathon_preminary`

## Work Completed
- [x] Phase A — requirements extraction from Problem_Statement.pdf + Rule_Language.pdf (ps_raw.txt, rl_raw.txt faithful dumps; problem.md garbled, not authoritative)
- [x] REQUIREMENTS_MATRIX.md — endpoints, fields, types, 400/409/422 contract, pipeline, money/holds/verdicts/freeze, OOO/idempotency/concurrency, scoring, 10 ambiguities Am1–Am10
- [x] Phase B/C/D — implementation:
  - `rules.py` — deterministic English→rule compiler (no LLM): norm, outcome/stop parsing, condition/outcome splitting, quote/paren masking, split_top, gazetteer for all built-ins + 39 f.* features, operator/value extraction, all/any/not tree building, compile_ruleset + evaluate_ruleset + condition_facts
  - `features.py` — FactReader/Facts computing every f.* keyword and built-in fact (account.balance, txn.hour, txn.geo_is_home, txn.amount_pct_of_monthly_avg, counterparty.*, feature windows/include-current)
  - `state.py` — per-session asyncio.Condition ordering engine: pending buffer, hole deadline/gap-abandon, duplicate/PAYLOAD_MISMATCH, STALE_SEQ, no inline STALE_SEQ for waiting requests, bounded buffers
  - `engine.py` — 7-step money pipeline: money-in credit → ACCOUNT_FROZEN → INSUFFICIENT_FUNDS → rules → hold capacity (HOLD_CAPACITY_EXCEEDED) → freeze action → apply/store; ANALYST_VERDICT resolution; INTERNAL credits; freeze set
  - `validator.py` — exact 400/409/422 precedence and type/int bounds fixes
  - `main.py` — FastAPI /health (200 {"status":"ok"}) and /decide; startup resilient (DB off when DATABASE_URL empty)
  - `config.py`, `db.py` — skeleton kept; in-memory when DATABASE_URL empty
- [x] Phase E — verification & logical error fixes:
  - `python -m pytest tests -q` → 7 passed
  - Night 0 replay over real HTTP matches expected body exactly (seq 6: HOLD, ["ACCOUNT_TAKEOVER"], ["R-ATO-03"], balance_after=65000, facts f.mins_since_sim_swap=15/counterparty.is_new=true/f.out_count_10m=0/f.failed_logins_45m=2)
  - Money mechanics smoke-tested: HOLD → capacity exhaustion → APPROVE+HOLD_CAPACITY_EXCEEDED → ANALYST_VERDICT LEGIT capture → INTERNAL transfer credit → FRAUD verdict confirmed_fraud → FREEZE
  - All three review agents (rules.py, engine/state/features, validator/main) confirmed contract-faithful with no critical mismatches
  - Logical errors fixed:
    1. `engine.py:_compile_start` now returns 422 COMPILATION_FAILED on ruleset compilation failure (was silently returning 200 ACK with rules=None)
    2. `rules.py:parse_atom` — enum plain-word phrasings ("sent by RTGS", "elderly customers", "paid online", "it is fraud", "a card payment", "aged 60 or more") now resolve to eq <value> instead of never-matching
    3. `rules.py:parse_atom` — "failed to log in" now maps to event.success eq false (removed lookahead requiring "true")
    4. `validator.py:132` — gap_timeout_ms validation relaxed from <= 0 to < 0 (PS doesn't require > 0)
    5. `validator.py:157-158` — removed unreachable MALFORMED_JSON check (already handled in main.py)
    6. `features.py:counterparty.is_new` — distinguishes absent key (missing) from null value (True)

## Decisions Made
- Deterministic English rule parser (no LLM) — latency, determinism, 8 s compile budget.
- Compiler never 422s on well-formed desk text; unknown/undefined facts → always-missing leaves (leaf false).
- Rule combination (spec-ambiguous, flagged Am4): evaluate enabled rules in priority order (ties by id ascending); collect all matches until a matching `stop` rule; decision = highest severity among matched (DECLINE > HOLD > APPROVE); reason_codes from all matched rules in order deduped; final DECLINE + matched DECLINE rule with freeze:true → FREEZE.
- Facts echo = leaves of evaluated enabled rules only, traversal order, deduped, missing → null; event.* fields not echoed.
- Gap timeout = config.gap_timeout_ms (1500 ms); late copy arriving ≥4 s after slot given up → 409 STALE_SEQ; per-request limit 8 s; gap/OOO wait never blocks other requests; rules engine runs only for money-out events.
- Money-in auto-APPROVE ["NONE"]; non-money events return ACK {"decision":"ACK","reason_codes":["NONE"],"matched_rules":[],"actions":[]}.
- Memory-only persistence when DATABASE_URL empty; DB persistence deprioritized due to time.
- One worker (state is per-session in memory).

## Files Changed
New/modified in this session: `rules.py`, `features.py`, `state.py`, `engine.py`, `validator.py`, `main.py`, `config.py`, `db.py`, `README.md`, `render.yaml`, `Dockerfile`, `.dockerignore`, `HANDOFF.md`.
Not committed to git yet (untracked/new): `test.json`, `night0_dump.txt`, `ps_raw.txt`, `rl_raw.txt`, `Problem_Statement.pdf`, `Rule_Language.pdf`, plus docs (AGENTS.md, DESIGN.md, PLAN.md, AUDIT_REPORT.md, TEST_CASES.md, etc.)
Last commit: `d3dc50a` "Fix logical errors: 422 on compile failure, enum plain-word phrasings, failed login parsing, gap_timeout_ms validation" (pushed to origin/main). Prior: `26651b9`, `7be1070`, `deefcb2`, `aabe327`, `02bbd96`.

## Blockers / Open Questions
- Public HTTPS URL still required before 22:00. Fastest route: Render → New → Blueprint → select `hamim9994/ruet_hacathon_preminary`; build `pip install -r requirements.txt`, start `uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1`, health check path `/health`.
- Am4 (multi-rule decision combination) implemented as strictest-wins assumption (flagged, documented in README).
- `/decide` error paths (MALFORMED_JSON/MISSING_FIELD/INVALID_FIELD/UNKNOWN_TYPE/UNKNOWN_SESSION/UNKNOWN_ACCOUNT/PAYLOAD_MISMATCH/STALE_SEQ/COMPILATION_FAILED) not yet exercised by tests beyond validator unit checks.

## Next Steps (for submission)
1. Deploy to Render (public HTTPS). Verify `GET /health` → 200 `{"status":"ok"}` over HTTPS.
2. Commit + push final state (commit hash for submission).
3. Submit: public HTTPS base URL, GitHub repo URL, exact commit hash, README.
4. Keep service online + unchanged through 2026-12-14 22:00.

## Resume Instructions
- `cd D:/Hamim/project/ruet_hacathon_preminary`
- `python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1` (set DATABASE_URL= for in-memory)
- `python -m pytest tests -q` → 7 passed
- Reference: `test.json` (Night 0 fixture), `night0_dump.txt` (expected deliveries), `rl_raw.txt` (Rule Language faithful text, authoritative), `ps_raw.txt` (Problem Statement faithful text)

## Local Environment Setup — 2026-12-10 21:25 +06:00
- Status: requirements installed; local API is responding on port 8000.
- Fixed `requirements.txt`: `psycopg_pool==7.0.2` was unavailable; pinned available `3.3.4`. Added missing `requests==2.34.2`, required by `tests/test_money_http.py`.
- Installed all requirements in `.venv` with `python -m pip install -r requirements.txt`; installation succeeded.
- `python -m pip check` reported no broken requirements.
- Port 8000 was already served by a Uvicorn process; verified `GET http://127.0.0.1:8000/health` returned HTTP 200 and `{"status":"ok"}`. Left the existing process untouched.
- Test run against the running server: `53 passed, 5 failed, 104 skipped`. Failures are existing rule-parser assertions in `tests/test_rules_text.py` (`enum_is_one_of`, `enum_is_none_of`, `enum_neq_polarity`, `contains_any_convention`, `memo_is_missing`); not changed as they are outside the setup/run task.
- Resume/use: `http://127.0.0.1:8000`; if starting a fresh process, use `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1` after confirming port 8000 is free.

## README Refresh — 2026-12-10
- Reworked `README.md` with project overview, methodology, supported event inputs, response/status formats, response-time contract notes, local run/test instructions, Render deployment, and AI-tool credits.
- Clarified that the API uses deterministic rule parsing at runtime and does not call an LLM; identified AI coding assistants used during development.
- Documented the 8-second contract budget and 7-second internal sequence wait without claiming measured latency.
- Validation: `git diff --check` passed. No tests run; documentation-only change.

## Live Render URL — 2026-12-10 21:58 +06:00
- Added the Render base URL and `/health` link near the README introduction.
- Verified `https://ruet-hacathon-preminary.onrender.com/health` returned HTTP 200 with `{"status":"ok"}`.
