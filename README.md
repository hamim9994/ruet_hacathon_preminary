# Night Watch — Byte City AI Hackathon (Preliminary Round)

HTTP service that replays simulated banking nights and enforces the bank's
spoken-English fraud ruleset in real time.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{"status":"ok"}` with HTTP 200 |
| POST | `/decide` | Receives one event, returns one response (PS §8) |

## Tech stack

- Python 3.12, FastAPI, Uvicorn (single process, single worker — state is per session in memory)
- Deterministic hand-written English→rule compiler (`rules.py`) — no LLM, no external calls
- Feature engine (`features.py`) computes every `f.*` keyword and built-in fact from the night's history
- Ledger/pipeline (`engine.py`): balances, holds, analyst capacity, verdicts, freeze
- `state.py`: sequence cursor, out-of-order buffer with `gap_timeout_ms`, idempotency, duplicate/stale handling
- `validator.py`: exact 400/409/422 contract

## Run locally

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

`GET http://localhost:8000/health` → `{"status":"ok"}`

## Tests

```bash
python -m pytest tests -q
```

`tests/test_phase1.py` replays Night 0 (`test.json`, night P-03) exactly —
including the out-of-order wave — and checks duplicates, payload mismatch,
malformed JSON, unknown session and the full expected body of seq 6.

## Deploy (Render)

`render.yaml` describes a free Python web service:

1. Push this repository to GitHub.
2. Render → New → Blueprint → select the repo (or New Web Service with
   build `pip install -r requirements.txt`, start
   `uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1`).
3. Health check path: `/health`.

`Dockerfile` is provided for any Docker host (Render Docker, Fly, VPS).

> State is held in memory per `session_id`; run exactly **one** worker so all
> requests for a night reach the same process.

## AI tools used

- OpenCode (DeepSeek V4.1 Flash) — implementation, review and tests.
- Earlier phases: Freebuff (requirements extraction, design), Codex (plan/audit notes).

## Ambiguities handled (documented, not guessed silently)

- Multiple non-stop matching rules: all matching rule ids are reported in
  evaluation order; the strictest decision wins (`DECLINE > HOLD > APPROVE`);
  freeze applies when the final decision is `DECLINE` and a matched `DECLINE`
  rule says `freeze`.
- `facts` echoes only non-`event.*` facts read by **evaluated enabled** rules,
  in first-read order, `null` when missing.
