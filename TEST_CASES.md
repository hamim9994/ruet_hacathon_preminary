# Test Cases — Derived from `test.json` (Night 0, P-03)

Source: `test.json` (night `P-03`, path `main`, session `S-014`). Expected status/body per delivery as given.

## Night 0 replay (must match exactly)

| Delivery | Wave | Seq | Type | Expected status | Expected decision | Expected reason_codes | Expected matched_rules | Notes |
|---|---|---|---|---|---|---|---|---|
| 1 | seq | 1 | SESSION_START | 200 | ACK | ["NONE"] | [] | config R-1; balance A-113=80000 |
| 2 | seq | 2 | LOGIN | 200 | ACK | ["NONE"] | [] | failed login #1 |
| 3 | ooo | 3 | LOGIN | 200 | ACK | ["NONE"] | [] | failed login #2, out of order |
| 4 | ooo | 4 | SIM_SWAP | 200 | ACK | ["NONE"] | [] | sim swap at 23:05 |
| 5 | seq | 5 | RULES_UPDATE | 200 | ACK | ["NONE"] | [] | R-2 (R-ATO-02, R-ATO-03) |
| 6 | seq | 6 | TRANSFER | 200 | HOLD | ["ACCOUNT_TAKEOVER"] | ["R-ATO-03"] | facts: mins_since_sim_swap=15, is_new=true, out_count_10m=0, failed_logins_45m=2; balance_after=65000 |
| 7 | seq | 7 | SESSION_END | 200 | ACK | ["NONE"] | [] | — |

## Additional edge cases to derive from the same fixture
- Duplicate of seq 6 (same payload) → replay seq 6 response exactly, even after rules changed.
- Duplicate of seq 6 with different payload → 409 PAYLOAD_MISMATCH.
- Seq 3 arriving after night moved past it → 409 STALE_SEQ.
- Invalid JSON / missing field on any seq → 400 appropriate code; seq not consumed.
- RULES_UPDATE with uncompilable English → 422; previous ruleset stays.
- SESSION_START with uncompilable English → 422; night exists with defaults.

## Notes
- `saved_reference`/`saved_if_answered` = -22500.0 (Taka scoring reference for P-03).
- Night 0 is practice only; hidden nights use other accounts/rules/thresholds. Do not hardcode answers.