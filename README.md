# Night Watch

### Real-time fraud decisions for simulated banking events

Night Watch is a stateful HTTP API built for the **Byte City — AI Hackathon preliminary round**. It accepts a bank event stream, compiles desk-written English fraud rules into deterministic conditions, calculates transaction facts, and returns a decision with the resulting actions.

## Live API

- **Base URL:** [https://ruet-hacathon-preminary.onrender.com/](https://ruet-hacathon-preminary.onrender.com/)
- **Health check:** [https://ruet-hacathon-preminary.onrender.com/health](https://ruet-hacathon-preminary.onrender.com/health)

> **Runtime note:** The deployed API does not call an LLM or other external AI service. Rule parsing and transaction decisions are deterministic.

---

## What it does

- Accepts session events in JSON and validates each event against its type.
- Preserves event order per session, including duplicate, stale, and out-of-order events.
- Compiles English fraud rules into a condition tree when a session starts or rules are updated.
- Evaluates money-out events against account state, event history, and calculated features.
- Applies ledger effects such as debits, holds, credits, and account freezes.
- Returns a structured response for every accepted event.

## Methodology

1. **Validate the request.** Check the common event envelope, timestamp, event type, and event-specific fields.
2. **Order events.** Keep a sequence cursor for each session. Buffer out-of-order events for the configured gap timeout, replay exact duplicates, and reject conflicting or stale events.
3. **Compile the rules.** At `SESSION_START` or `RULES_UPDATE`, parse each rule's English condition and outcome into deterministic rule data.
4. **Build transaction facts.** Combine the current event with the session's account and event history to calculate built-in and `f.*` features.
5. **Evaluate money-out events.** Check frozen status and available funds, then evaluate enabled rules in priority order. A matching stop rule ends evaluation; otherwise the strictest matching decision wins (`DECLINE` > `HOLD` > `APPROVE`).
6. **Apply the result.** Update balances, reservations, hold capacity, or freeze state as appropriate.
7. **Return JSON.** Include the decision, reason codes, matched rules, actions, and applicable balance/fact details.

Money-in events are credited automatically. Non-money events update session history and generally return an `ACK`.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check; returns `{"status":"ok"}` |
| `POST` | `/decide` | Validate and process one event |

### Input format

Send a single event object as the **top-level JSON body**. Do not wrap it in an `"event"` property or include test-harness fields such as `"wave"`, `"status"`, or `"body"`.

Every event requires `session_id`, positive integer `seq`, `type`, `ts`, and `received_at`. Timestamps must include a timezone. Additional fields depend on the event type.

Example `SESSION_START` request:

```json
{
  "session_id": "S-014",
  "seq": 1,
  "received_at": "2026-12-10T22:30:00+06:00",
  "ts": "2026-12-10T22:30:00+06:00",
  "type": "SESSION_START",
  "config": {
    "night_start": "2026-12-10T22:30:00+06:00",
    "night_end": "2026-12-11T04:00:00+06:00",
    "hold_capacity_per_hour": 5,
    "gap_timeout_ms": 1500,
    "accounts": [
      {
        "account_id": "A-113",
        "customer_id": "C-113",
        "balance": 80000
      }
    ],
    "rules": {
      "version": "R-1",
      "default": {
        "decision": "APPROVE",
        "reason": "NONE"
      },
      "rules": []
    }
  }
}
```

### Supported event types

All types use the common event envelope above.

| Type | Additional required fields |
|---|---|
| `SESSION_START` | `config` |
| `RULES_UPDATE` | `rules` |
| `SESSION_END` | None |
| `SIM_SWAP` | `customer` |
| `LOGIN` | `customer`, `device_id`, `geo`, `success` |
| `DEVICE_CHANGE` | `customer`, `old_device_id`, `new_device_id` |
| `PASSWORD_RESET` | `customer`, `device_id`, `method` |
| `BENEFICIARY_ADD` | `customer`, `beneficiary` |
| `TRANSFER` | `customer`, `account_id`, positive integer `amount`, `rail`, `device_id`, `geo`, `counterparty` |
| `MFS_CASHOUT` | `customer`, `account_id`, positive integer `amount`, `agent_id`, `geo` |
| `CARD_TXN` | `customer`, `account_id`, positive integer `amount`, `card_id`, `merchant`, `entry_mode` |
| `BILL_PAY` | `customer`, `account_id`, positive integer `amount`, `biller_category` |
| `SALARY_CREDIT` | `customer`, `account_id`, positive integer `amount`, `source` |
| `REMITTANCE_IN` | `customer`, `account_id`, positive integer `amount`, `source_country` |
| `ANALYST_VERDICT` | `ref_seq`, `verdict` (`FRAUD` or `LEGIT`) |

The API validates nested objects such as `customer`, `counterparty`, `merchant`, and `config`; invalid or missing fields return a JSON error.

### Responses

Successful requests return HTTP `200`. The response body depends on the event; for example, a non-money event may return:

```json
{
  "decision": "ACK",
  "reason_codes": ["NONE"],
  "matched_rules": [],
  "actions": []
}
```

Common error statuses:

| HTTP status | Meaning |
|---|---|
| `400` | Malformed JSON or invalid/missing event data |
| `409` | Conflicting duplicate payload or stale sequence |
| `422` | Rule compilation failed |

## Response time

- The problem contract uses an **8-second request timeout budget**. This is a contract limit, not a measured latency benchmark.
- The session's `gap_timeout_ms` controls how long an out-of-order event can wait for an earlier sequence number. The example uses **1,500 ms**.
- The ordering manager has a **7-second internal wait limit**. Normal in-order events do not need to wait for a sequence gap.
- Actual latency depends on the host, network, and load. No p50/p95 or production benchmark is claimed.

## Technology

- **Python 3.12**
- **FastAPI** and **Uvicorn**
- Explicit request validation
- Deterministic English-rule compiler and feature engine
- Optional PostgreSQL persistence; without `DATABASE_URL`, session data is held in memory

> Run one worker when using in-memory state so all events for a session reach the same process.

## Run locally

```bash
python -m venv .venv
```

Activate the virtual environment, then install dependencies and start the API:

```bash
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
```

Check `http://127.0.0.1:8000/health` for the health response.

## Tests

```bash
python -m pytest tests -q
```

The black-box HTTP tests in `tests/test_money_http.py` expect a running API on port `8012` by default. Start it in another terminal, or set `NIGHT_API_BASE` to the server URL before running the tests.

## Deploy on Render

The included [`render.yaml`](./render.yaml) configures a Python web service, installs `requirements.txt`, runs one Uvicorn worker, and uses `/health` as its health check.

1. Push the repository to GitHub.
2. In Render, choose **New + → Blueprint** and select the repository.
3. Apply the Blueprint and wait for the deployment to finish.
4. Verify `https://<your-service>.onrender.com/health` returns HTTP `200`.

## AI tools used

AI assistants helped build and document the project; they are **not called by the running API**.

- **OpenCode with DeepSeek V4.1 Flash** — implementation assistance, code review, and test support.
- **Freebuff** — requirements extraction and design support.
- **Codex** — planning and audit notes.
- **GitHub Copilot in VS Code** — environment setup and README/documentation assistance.

## Design decisions

- **Deterministic runtime:** English rule compilation and evaluation run locally without model calls, keeping results repeatable and avoiding external AI latency.
- **Rule combination:** Matching rules are reported in evaluation order; the strictest decision wins unless a matching stop rule ends evaluation.
- **Bounded sequencing wait:** Out-of-order events wait only for the configured gap timeout, subject to the internal request wait limit.
- **Single-process state:** In-memory sessions are process-local; use one worker for consistent ordering and state.
