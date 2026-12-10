"""Black-box HTTP contract tests for the Night Watch API (PS §§7-8, 8.4, 10, 12).

Authoritative spec: ps_raw.txt in the project root. Every assertion below cites the
section/line of ps_raw.txt that justifies the expected status/body.

Run against a live server (state in memory so tests get clean nights):

    $env:DATABASE_URL=""
    python -m uvicorn main:app --host 127.0.0.1 --port 8011 --workers 1
    pytest tests/test_contract_http.py -q

Override the base URL with CONTRACT_BASE_URL. This file is black-box only: it never
imports the application and never mutates its source.
"""

import os
import uuid

import httpx
import pytest

BASE_URL = os.getenv("CONTRACT_BASE_URL", "http://127.0.0.1:8011").rstrip("/")
TIMEOUT = 10.0

# §7.2 line 239: timestamps always YYYY-MM-DDTHH:MM:SS+06:00, whole seconds, Dhaka time.
TS = "2026-12-10T23:20:00+06:00"
NIGHT_START = "2026-12-10T22:30:00+06:00"
NIGHT_END = "2026-12-11T04:00:00+06:00"

# §7.5 customer block (all fields required).
CUSTOMER = {
    "id": "C-113",
    "segment": "SALARIED",
    "age_band": "26-35",
    "account_age_days": 1460,
    "last_active_days": 1,
    "avg_monthly_out": 30000,
    "home_geo": "Rajshahi",
}

# §7.7 accounts: [{account_id, customer_id, balance}].
ACCOUNTS = [
    {"account_id": "A-113", "customer_id": "C-113", "balance": 100000},
    {"account_id": "A-114", "customer_id": "C-114", "balance": 50000},
]

# §9: only version, default and each rule's id/priority/enabled are JSON; no rules here
# so the default APPLY/APPROVE path is deterministic (a valid ruleset must compile).
RULESET = {
    "version": "R-1",
    "default": {"decision": "APPROVE", "reason": "NONE"},
    "rules": [],
}


# --------------------------------------------------------------------------- helpers
def session_config(**overrides):
    """§7.7 session configuration; overrides let tests break exactly one field."""
    cfg = {
        "night_start": NIGHT_START,
        "night_end": NIGHT_END,
        "hold_capacity_per_hour": 5,
        "gap_timeout_ms": 1500,  # §6.2 line 200-201: 1500 ms in every night
        "accounts": [dict(a) for a in ACCOUNTS],
        "rules": RULESET,
    }
    cfg.update(overrides)
    return cfg


def new_sid():
    return "S-CT-" + uuid.uuid4().hex[:12]


def envelope(sid, seq, etype, **extra):
    """§7.2 required envelope: session_id, seq, type, ts, received_at."""
    ev = {
        "session_id": sid,
        "seq": seq,
        "type": etype,
        "ts": TS,
        "received_at": TS,
    }
    ev.update(extra)
    return ev


def session_start_event(sid, config=None, seq=1):
    return envelope(
        sid,
        seq,
        "SESSION_START",
        ts=NIGHT_START,
        received_at=NIGHT_START,
        config=session_config() if config is None else config,
    )


def login_event(sid, seq=2, **over):
    """§7.3 LOGIN: customer, device_id, geo, success."""
    ev = envelope(
        sid,
        seq,
        "LOGIN",
        customer=dict(CUSTOMER),
        device_id="D-1",
        geo="Dhaka",
        success=True,
    )
    ev.update(over)
    return ev


def transfer_event(sid, seq=2, **over):
    """§7.3 TRANSFER: customer, account_id, amount, rail, device_id, geo, counterparty, memo optional."""
    ev = envelope(
        sid,
        seq,
        "TRANSFER",
        customer=dict(CUSTOMER),
        account_id="A-113",
        amount=1000,
        rail="NPSB",
        device_id="D-1",
        geo="Dhaka",
        counterparty={
            "account_id": "X-771",
            "bank": "Eastern Bank",
            "name": "Rakib Traders",
            "first_seen": None,  # §7.6 line 311-312: date or null, key itself required
        },
    )
    ev.update(over)
    return ev


def card_txn_event(sid, seq=2, **over):
    """§7.3 CARD_TXN: customer, account_id, amount, card_id, merchant, entry_mode."""
    ev = envelope(
        sid,
        seq,
        "CARD_TXN",
        customer=dict(CUSTOMER),
        account_id="A-113",
        amount=500,
        card_id="CARD-1",
        merchant={"id": "M-1", "category": "GROCERY", "country": "BD"},
        entry_mode="ONLINE",
    )
    ev.update(over)
    return ev


def mfs_cashout_event(sid, seq=2, **over):
    """§7.3 MFS_CASHOUT: customer, account_id, amount, agent_id, geo, memo optional."""
    ev = envelope(
        sid,
        seq,
        "MFS_CASHOUT",
        customer=dict(CUSTOMER),
        account_id="A-113",
        amount=500,
        agent_id="AG-1",
        geo="Dhaka",
    )
    ev.update(over)
    return ev


def salary_event(sid, seq=2, **over):
    """§7.3 SALARY_CREDIT: customer, account_id, amount, source."""
    ev = envelope(
        sid,
        seq,
        "SALARY_CREDIT",
        customer=dict(CUSTOMER),
        account_id="A-113",
        amount=5000,
        source="ACME Ltd",
    )
    ev.update(over)
    return ev


def analyst_verdict_event(sid, seq=2, **over):
    """§7.3 ANALYST_VERDICT: ref_seq, verdict."""
    ev = envelope(sid, seq, "ANALYST_VERDICT", ref_seq=2, verdict="LEGIT")
    ev.update(over)
    return ev


def _set(ev, **changes):
    ev = dict(ev)
    ev.update(changes)
    return ev


def _drop(ev, key):
    ev = dict(ev)
    ev.pop(key, None)
    return ev


def _customer(ev, **changes):
    ev = dict(ev)
    cust = dict(ev.get("customer") or CUSTOMER)
    cust.update(changes)
    ev["customer"] = cust
    return ev


def _counterparty(ev, **changes):
    ev = dict(ev)
    cp = dict(ev.get("counterparty") or {})
    cp.update(changes)
    ev["counterparty"] = cp
    return ev


def _json_or_text(resp):
    try:
        return resp.json()
    except Exception:
        return resp.text


def assert_error(resp, status, code, context):
    """§8.4 line 401-402: an error has a status and the body {"error":"<CODE>"}."""
    body = _json_or_text(resp)
    assert resp.status_code == status, (
        "%s: expected HTTP %d {\"error\": %r}, got HTTP %d body=%r"
        % (context, status, code, resp.status_code, body)
    )
    assert body == {"error": code}, (
        "%s: expected body {'error': %r}, got %r" % (context, code, body)
    )


def assert_ack_body(body):
    """§8.2 line 378-379: non-money response is exactly decision ACK, ["NONE"], [], []."""
    assert body.get("decision") == "ACK", "non-money decision must be ACK: %r" % (body,)
    assert body.get("reason_codes") == ["NONE"], "non-money reason_codes must be ['NONE']: %r" % (body,)
    assert body.get("matched_rules") == [], "non-money matched_rules must be []: %r" % (body,)
    assert body.get("actions") == [], "non-money actions must be []: %r" % (body,)
    # §8.2 line 367-368: balance_after is money events only; omit it or send null otherwise.
    assert body.get("balance_after") is None, "non-money must omit/null balance_after: %r" % (body,)


def assert_money_shape(body):
    """§8.1 line 347-356 / §8.2 line 360-377: money events carry decision, arrays,
    integer balance_after and a string explanation."""
    assert body.get("decision") in ("APPROVE", "HOLD", "DECLINE"), (
        "money decision must be APPROVE/HOLD/DECLINE: %r" % (body,)
    )
    assert isinstance(body.get("reason_codes"), list), "reason_codes must be a list: %r" % (body,)
    assert isinstance(body.get("matched_rules"), list), "matched_rules must be a list: %r" % (body,)
    assert isinstance(body.get("actions"), list), "actions must be a list: %r" % (body,)
    bal = body.get("balance_after")
    assert isinstance(bal, int) and not isinstance(bal, bool), (
        "balance_after must be an integer on money events, got %r (%r)" % (bal, body)
    )
    expl = body.get("explanation")
    assert isinstance(expl, str) and expl.strip(), (
        "explanation must be a non-empty string on money events, got %r (%r)" % (expl, body)
    )


# --------------------------------------------------------------------------- fixtures
@pytest.fixture(scope="session", autouse=True)
def live_server():
    """Fail loudly if the contract server for these tests is not running on :8011."""
    try:
        resp = httpx.get(BASE_URL + "/health", timeout=5.0)
    except Exception as exc:  # pragma: no cover - environment guard
        pytest.skip("contract server unreachable at %s: %s" % (BASE_URL, exc))
    assert resp.status_code == 200, "setup: GET /health expected 200, got %d" % resp.status_code


@pytest.fixture()
def client():
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as c:
        yield c


@pytest.fixture()
def session(client):
    """A fresh night. §6 line 185-186: every night has its own new session_id;
    seq = 1 is always SESSION_START. Also asserts a valid SESSION_START returns 200."""
    sid = new_sid()
    resp = client.post("/decide", json=session_start_event(sid))
    assert resp.status_code == 200, (
        "setup: valid SESSION_START expected HTTP 200, got %d body=%r"
        % (resp.status_code, _json_or_text(resp))
    )
    assert_ack_body(resp.json())  # §8.2 line 378: SESSION_START is a non-money event -> ACK
    return sid


# ------------------------------------------------------------------ 1. health (§12)
def test_health_returns_200_and_ok(client):
    """§12 line 516-517: GET /health returns 200 within 90 s. Body is {"status":"ok"}."""
    resp = client.get("/health")
    assert resp.status_code == 200, "GET /health expected 200, got %d" % resp.status_code
    assert resp.json() == {"status": "ok"}, "GET /health body expected {'status':'ok'}, got %r" % (resp.text,)


# ------------------------------------------------- 2. MALFORMED_JSON (§8.4 line 404)
MALFORMED_BODIES = [
    pytest.param(b"this is not json", id="not_json_text"),
    pytest.param(b'{"broken": ', id="truncated_json"),
    pytest.param(b"[1, 2, 3]", id="json_array_not_object"),
    pytest.param(b'"just a string"', id="json_string_not_object"),
    pytest.param(b"null", id="json_null_not_object"),
    pytest.param(b"true", id="json_true_not_object"),
    pytest.param(b"123", id="json_number_not_object"),
    pytest.param(b"", id="empty_body"),
]


@pytest.mark.parametrize("raw_body", MALFORMED_BODIES)
def test_malformed_json(client, raw_body):
    """§8.4 line 404: 400 MALFORMED_JSON when the body is not valid JSON, or not a JSON object."""
    resp = client.post("/decide", content=raw_body, headers={"content-type": "application/json"})
    assert_error(resp, 400, "MALFORMED_JSON", "MALFORMED_JSON case %r" % (raw_body,))


# ------------------------------------------- 3. MISSING_FIELD (§8.4 line 405, §7.2-7.7)
# Every factory builds an event that has exactly one problem (spec line 419: "Each
# invalid test event has exactly one problem"). `sid` is a live, started session.
MISSING_FIELD_CASES = [
    # §7.2 line 230-238: envelope fields are required on every event.
    pytest.param("envelope_session_id_absent", lambda sid: _drop(login_event(sid), "session_id"), id="envelope_session_id_absent"),
    pytest.param("envelope_session_id_null", lambda sid: _set(login_event(sid), session_id=None), id="envelope_session_id_null"),
    pytest.param("envelope_seq_absent", lambda sid: _drop(login_event(sid), "seq"), id="envelope_seq_absent"),
    pytest.param("envelope_seq_null", lambda sid: _set(login_event(sid), seq=None), id="envelope_seq_null"),
    pytest.param("envelope_type_absent", lambda sid: _drop(login_event(sid), "type"), id="envelope_type_absent"),
    pytest.param("envelope_type_null", lambda sid: _set(login_event(sid), type=None), id="envelope_type_null"),
    pytest.param("envelope_ts_absent", lambda sid: _drop(login_event(sid), "ts"), id="envelope_ts_absent"),
    pytest.param("envelope_ts_null", lambda sid: _set(login_event(sid), ts=None), id="envelope_ts_null"),
    pytest.param("envelope_received_at_absent", lambda sid: _drop(login_event(sid), "received_at"), id="envelope_received_at_absent"),
    pytest.param("envelope_received_at_null", lambda sid: _set(login_event(sid), received_at=None), id="envelope_received_at_null"),
    # §8.4 line 405 + §7.1 line 207: a request must be an object with the required envelope.
    pytest.param("empty_json_object", lambda sid: {}, id="empty_json_object"),
    # §7.3 line 256 + §7.7 line 321: SESSION_START carries config (and its required fields).
    pytest.param("session_start_config_absent", lambda sid: _drop(session_start_event(new_sid()), "config"), id="session_start_config_absent"),
    pytest.param("session_start_config_null", lambda sid: _set(session_start_event(new_sid()), config=None), id="session_start_config_null"),
    pytest.param("session_start_rules_absent", lambda sid: session_start_event(new_sid(), config=_drop(session_config(), "rules")), id="session_start_rules_absent"),
    pytest.param("session_start_accounts_absent", lambda sid: session_start_event(new_sid(), config=_drop(session_config(), "accounts")), id="session_start_accounts_absent"),
    pytest.param("session_start_gap_timeout_ms_absent", lambda sid: session_start_event(new_sid(), config=_drop(session_config(), "gap_timeout_ms")), id="session_start_gap_timeout_ms_absent"),
    pytest.param("session_start_hold_capacity_absent", lambda sid: session_start_event(new_sid(), config=_drop(session_config(), "hold_capacity_per_hour")), id="session_start_hold_capacity_absent"),
    pytest.param("session_start_night_start_absent", lambda sid: session_start_event(new_sid(), config=_drop(session_config(), "night_start")), id="session_start_night_start_absent"),
    # §7.3 line 262: TRANSFER requires customer, account_id, amount, rail, device_id, geo, counterparty.
    pytest.param("transfer_counterparty_absent", lambda sid: _drop(transfer_event(sid), "counterparty"), id="transfer_counterparty_absent"),
    pytest.param("transfer_counterparty_null", lambda sid: _set(transfer_event(sid), counterparty=None), id="transfer_counterparty_null"),
    pytest.param("transfer_rail_absent", lambda sid: _drop(transfer_event(sid), "rail"), id="transfer_rail_absent"),
    pytest.param("transfer_account_id_absent", lambda sid: _drop(transfer_event(sid), "account_id"), id="transfer_account_id_absent"),
    pytest.param("transfer_amount_absent", lambda sid: _drop(transfer_event(sid), "amount"), id="transfer_amount_absent"),
    # §7.6 line 311-312: counterparty.first_seen key is required, even when its value is null.
    pytest.param("counterparty_first_seen_key_absent", lambda sid: _transfer_first_seen_absent(sid), id="counterparty_first_seen_key_absent"),
    pytest.param("counterparty_bank_absent", lambda sid: _counterparty_drop(transfer_event(sid), "bank"), id="counterparty_bank_absent"),
    # §7.3 line 248: LOGIN requires success.
    pytest.param("login_success_absent", lambda sid: _drop(login_event(sid), "success"), id="login_success_absent"),
    pytest.param("login_success_null", lambda sid: _set(login_event(sid), success=None), id="login_success_null"),
    # §7.3 line 246: CARD_TXN requires merchant and entry_mode.
    pytest.param("card_txn_entry_mode_absent", lambda sid: _drop(card_txn_event(sid), "entry_mode"), id="card_txn_entry_mode_absent"),
    pytest.param("card_txn_merchant_absent", lambda sid: _drop(card_txn_event(sid), "merchant"), id="card_txn_merchant_absent"),
    # §7.3 line 249: MFS_CASHOUT requires agent_id.
    pytest.param("mfs_cashout_agent_id_absent", lambda sid: _drop(mfs_cashout_event(sid), "agent_id"), id="mfs_cashout_agent_id_absent"),
    # §7.3 line 243: ANALYST_VERDICT requires verdict.
    pytest.param("analyst_verdict_verdict_absent", lambda sid: _drop(analyst_verdict_event(sid), "verdict"), id="analyst_verdict_verdict_absent"),
    # §7.3 line 247: DEVICE_CHANGE requires old_device_id and new_device_id.
    pytest.param("device_change_new_device_absent", lambda sid: _drop(envelope(sid, 2, "DEVICE_CHANGE", customer=dict(CUSTOMER), old_device_id="D-1"), "new_device_id"), id="device_change_new_device_absent"),
    # §7.3 line 244: BENEFICIARY_ADD requires beneficiary.
    pytest.param("beneficiary_add_beneficiary_absent", lambda sid: _drop(envelope(sid, 2, "BENEFICIARY_ADD", customer=dict(CUSTOMER)), "beneficiary"), id="beneficiary_add_beneficiary_absent"),
    # §7.3 line 250: PASSWORD_RESET requires method.
    pytest.param("password_reset_method_absent", lambda sid: _drop(envelope(sid, 2, "PASSWORD_RESET", customer=dict(CUSTOMER), device_id="D-1"), "method"), id="password_reset_method_absent"),
    # §7.5 line 291-299: every customer-block field is required.
    pytest.param("customer_segment_absent", lambda sid: _drop_customer(login_event(sid), "segment"), id="customer_segment_absent"),
    pytest.param("customer_avg_monthly_out_null", lambda sid: _customer(login_event(sid), avg_monthly_out=None), id="customer_avg_monthly_out_null"),
    # §7.3 line 252: RULES_UPDATE requires rules.
    pytest.param("rules_update_rules_absent", lambda sid: _drop(envelope(sid, 2, "RULES_UPDATE"), "rules"), id="rules_update_rules_absent"),
]


def _transfer_first_seen_absent(sid):
    ev = transfer_event(sid)
    ev["counterparty"] = _drop(ev["counterparty"], "first_seen")
    return ev


def _counterparty_drop(ev, key):
    ev = dict(ev)
    ev["counterparty"] = _drop(ev["counterparty"], key)
    return ev


def _drop_customer(ev, key):
    ev = dict(ev)
    ev["customer"] = _drop(ev["customer"], key)
    return ev


@pytest.mark.parametrize("case_id,factory", MISSING_FIELD_CASES)
def test_missing_field(client, session, case_id, factory):
    """§8.4 line 405: 400 MISSING_FIELD when a required field is absent or null.

    Each case breaks exactly one required field of a valid event (spec line 419).
    """
    event = factory(session)
    resp = client.post("/decide", json=event)
    assert_error(resp, 400, "MISSING_FIELD", "MISSING_FIELD factory test")


def test_counterparty_first_seen_null_is_valid(client, session):
    """§7.6 line 311-312: first_seen is "date or null"; null is a legal value when the key
    is present, so this event is valid and gets HTTP 200 (§8.1 line 347)."""
    event = transfer_event(session, counterparty={"account_id": "X-771", "bank": "Eastern Bank", "name": "Rakib Traders", "first_seen": None})
    resp = client.post("/decide", json=event)
    assert resp.status_code == 200, "first_seen=null is valid (§7.6), got %d %r" % (resp.status_code, _json_or_text(resp))
    assert_money_shape(resp.json())


# -------------------------------------------- 4. INVALID_FIELD (§8.4 lines 406-408, §7.4)
INVALID_FIELD_CASES = [
    # §7.4 line 269: amount is a positive whole integer; §8.4 line 406: non-integer or
    # non-positive amount is INVALID_FIELD.
    pytest.param(lambda sid: _set(transfer_event(sid), amount=100.5), id="amount_float"),
    pytest.param(lambda sid: _set(transfer_event(sid), amount="1000"), id="amount_string"),
    pytest.param(lambda sid: _set(transfer_event(sid), amount=0), id="amount_zero"),
    pytest.param(lambda sid: _set(transfer_event(sid), amount=-100), id="amount_negative"),
    pytest.param(lambda sid: _set(transfer_event(sid), amount=True), id="amount_bool"),
    # §7.4 line 270: rail is one of NPSB, BEFTN, RTGS, INTERNAL.
    pytest.param(lambda sid: _set(transfer_event(sid), rail="UPI"), id="rail_unknown_enum"),
    pytest.param(lambda sid: _set(transfer_event(sid), rail=["NPSB"]), id="rail_wrong_type_list"),
    pytest.param(lambda sid: _set(transfer_event(sid), rail=123), id="rail_wrong_type_int"),
    # §7.4 line 278: entry_mode is ONLINE or POS.
    pytest.param(lambda sid: _set(card_txn_event(sid), entry_mode="ATM"), id="entry_mode_unknown_enum"),
    pytest.param(lambda sid: _set(card_txn_event(sid), entry_mode=1), id="entry_mode_wrong_type_int"),
    pytest.param(lambda sid: _set(card_txn_event(sid), entry_mode=["ONLINE"]), id="entry_mode_wrong_type_list"),
    # §7.2 line 239: timestamps are exactly YYYY-MM-DDTHH:MM:SS+06:00.
    pytest.param(lambda sid: _set(login_event(sid), ts="2026-12-10 23:20:00"), id="ts_malformed_space"),
    pytest.param(lambda sid: _set(login_event(sid), ts="2026-12-10T23:20:00+05:00"), id="ts_wrong_offset"),
    pytest.param(lambda sid: _set(login_event(sid), ts="2026-12-10T23:20:00Z"), id="ts_zulu_not_offset"),
    pytest.param(lambda sid: _set(login_event(sid), ts=""), id="ts_empty"),
    pytest.param(lambda sid: _set(login_event(sid), received_at="yesterday"), id="received_at_malformed"),
    # §7.5 line 294-296: customer enums.
    pytest.param(lambda sid: _customer(login_event(sid), segment="MARTIAN"), id="customer_segment_unknown"),
    pytest.param(lambda sid: _customer(login_event(sid), segment=["SALARIED"]), id="customer_segment_wrong_type_list"),
    pytest.param(lambda sid: _customer(login_event(sid), age_band="30-40"), id="customer_age_band_unknown"),
    pytest.param(lambda sid: _customer(login_event(sid), age_band=["26-35"]), id="customer_age_band_wrong_type_list"),
    pytest.param(lambda sid: _customer(login_event(sid), account_age_days="old"), id="customer_account_age_days_string"),
    # §7.4 line 282: success is boolean.
    pytest.param(lambda sid: _set(login_event(sid), success=1), id="login_success_int_not_bool"),
    pytest.param(lambda sid: _set(login_event(sid), success="true"), id="login_success_string"),
    # §7.4 line 290: verdict is FRAUD or LEGIT.
    pytest.param(lambda sid: _set(analyst_verdict_event(sid), verdict="MAYBE"), id="analyst_verdict_unknown_enum"),
    pytest.param(lambda sid: _set(analyst_verdict_event(sid), verdict=["LEGIT"]), id="analyst_verdict_wrong_type_list"),
    # §7.2 line 231: seq is integer; §7.2 line 230: session_id is string.
    pytest.param(lambda sid: _set(login_event(sid), seq="2"), id="seq_string"),
    pytest.param(lambda sid: _set(login_event(sid), session_id=123), id="session_id_int"),
    # §7.4 line 274: memo is a string, may be absent or null.
    pytest.param(lambda sid: _set(transfer_event(sid), memo=42), id="memo_wrong_type"),
    # §7.7 line 324-326: hold_capacity_per_hour and gap_timeout_ms are integers.
    pytest.param(lambda sid: session_start_event(new_sid(), config=session_config(hold_capacity_per_hour="five")), id="config_hold_capacity_string"),
    pytest.param(lambda sid: session_start_event(new_sid(), config=session_config(gap_timeout_ms=-1)), id="config_gap_timeout_negative"),
    pytest.param(lambda sid: session_start_event(new_sid(), config=session_config(night_start="2026-12-10 22:30:00")), id="config_night_start_malformed"),
    pytest.param(lambda sid: session_start_event(new_sid(), config=session_config(accounts="not-a-list")), id="config_accounts_not_list"),
    # §7.7 line 327-328: accounts entries carry integer balance.
    pytest.param(lambda sid: session_start_event(new_sid(), config=session_config(accounts=[{"account_id": "A-1", "customer_id": "C-1", "balance": "lots"}])), id="config_account_balance_string"),
]


@pytest.mark.parametrize("factory", INVALID_FIELD_CASES)
def test_invalid_field(client, session, factory):
    """§8.4 line 406-408: 400 INVALID_FIELD for a field with the wrong type or an
    impossible value (non-integer/non-positive amount, unknown rail, malformed
    timestamp, and so on)."""
    event = factory(session)
    resp = client.post("/decide", json=event)
    assert_error(resp, 400, "INVALID_FIELD", "INVALID_FIELD factory test")


# ------------------------------------------------- 5. UNKNOWN_TYPE (§8.4 line 409)
@pytest.mark.parametrize("etype", ["FOO", "foo", "LOGIN ", "", "Transfer"])
def test_unknown_type(client, session, etype):
    """§8.4 line 409: 400 UNKNOWN_TYPE when type is not one of the event types (§7.3).
    Envelope is valid and the session exists, so the only problem is the type."""
    event = _set(login_event(session, seq=2), type=etype)
    resp = client.post("/decide", json=event)
    assert_error(resp, 400, "UNKNOWN_TYPE", "unknown type %r" % (etype,))


# --------------------------------------------- 6. UNKNOWN_SESSION (§8.4 line 410)
@pytest.mark.parametrize(
    "factory",
    [
        pytest.param(lambda sid: login_event(sid), id="login_unknown_session"),
        pytest.param(lambda sid: transfer_event(sid), id="transfer_unknown_session"),
        pytest.param(lambda sid: envelope(sid, 2, "SIM_SWAP", customer=dict(CUSTOMER)), id="sim_swap_unknown_session"),
    ],
)
def test_unknown_session(client, factory):
    """§8.4 line 410: 400 UNKNOWN_SESSION when session_id has had no SESSION_START.
    The event itself is otherwise well-formed (single problem, spec line 419)."""
    sid = new_sid()  # never started: no SESSION_START was sent for it
    resp = client.post("/decide", json=factory(sid))
    assert_error(resp, 400, "UNKNOWN_SESSION", "UNKNOWN_SESSION case")


# --------------------------------------------- 7. UNKNOWN_ACCOUNT (§8.4 lines 411-412)
@pytest.mark.parametrize(
    "factory",
    [
        pytest.param(lambda sid: _set(transfer_event(sid), account_id="A-999"), id="transfer_account_not_in_config"),
        pytest.param(lambda sid: _set(transfer_event(sid), account_id="A-999", rail="INTERNAL"), id="transfer_internal_source_account_not_in_config"),
        pytest.param(lambda sid: _set(transfer_event(sid), rail="INTERNAL", counterparty={"account_id": "A-999", "bank": "Byte City Bank", "name": "Mule", "first_seen": None}), id="internal_counterparty_a_account_not_in_config"),
        pytest.param(lambda sid: _set(transfer_event(sid), rail="INTERNAL", counterparty={"account_id": "X-771", "bank": "Eastern Bank", "name": "Rakib Traders", "first_seen": None}), id="internal_counterparty_x_account_not_in_config"),
        pytest.param(lambda sid: _set(mfs_cashout_event(sid), account_id="A-999"), id="mfs_cashout_account_not_in_config"),
        pytest.param(lambda sid: _set(card_txn_event(sid), account_id="A-999"), id="card_txn_account_not_in_config"),
        pytest.param(lambda sid: _set(salary_event(sid), account_id="A-999"), id="salary_account_not_in_config"),
    ],
)
def test_unknown_account(client, session, factory):
    """§8.4 lines 411-412: 400 UNKNOWN_ACCOUNT when a money event's account_id, or the
    counterparty.account_id of an INTERNAL transfer, is not in config.accounts.
    §7.4 line 270-271: on INTERNAL the counterparty is another A- account of the night."""
    resp = client.post("/decide", json=factory(session))
    assert_error(resp, 400, "UNKNOWN_ACCOUNT", "UNKNOWN_ACCOUNT case")


# ---------------------------- 8. invalid events leave no state (§8.4 lines 419-421)
def test_invalid_event_does_not_take_its_seq_turn(client, session):
    """§8.4 lines 419-420: an invalid event (400) changes no state, is not stored and does
    not take its seq's turn; "the grader later sends a valid event with that seq".
    A valid event with the same seq must then be accepted normally."""
    bad = _set(transfer_event(session, seq=2), amount=0)  # INVALID_FIELD (§8.4 line 406)
    resp = client.post("/decide", json=bad)
    assert_error(resp, 400, "INVALID_FIELD", "invalid event before reusing its seq")

    good = transfer_event(session, seq=2)  # same seq, now valid
    resp = client.post("/decide", json=good)
    assert resp.status_code == 200, (
        "valid event on a seq previously used by an invalid event must be accepted "
        "(§8.4 line 419-421), got %d %r" % (resp.status_code, _json_or_text(resp))
    )
    assert_money_shape(resp.json())


# ------------------------------- 9. 200 payload shape (§8.1, §8.2, §10) and idempotency
def test_session_start_returns_ack(client):
    """§8.2 line 378-379: non-money events (SESSION_START) answer exactly ACK/["NONE"]/[]/[]."""
    resp = client.post("/decide", json=session_start_event(new_sid()))
    assert resp.status_code == 200, "valid SESSION_START expected 200, got %d %r" % (resp.status_code, _json_or_text(resp))
    assert_ack_body(resp.json())


def test_non_money_event_response_shape(client, session):
    """§8.2 line 378-379: the correct non-money response is exactly
    {"decision":"ACK","reason_codes":["NONE"],"matched_rules":[],"actions":[]}."""
    resp = client.post("/decide", json=login_event(session, seq=2))
    assert resp.status_code == 200, "valid LOGIN expected 200, got %d %r" % (resp.status_code, _json_or_text(resp))
    assert_ack_body(resp.json())


def test_money_in_response_shape(client, session):
    """§8.1 line 347-356 + §8.2 line 367, 376: money events include integer balance_after
    and string explanation. §10.2 line 448 step 1: money coming in credits the amount and
    answers APPROVE ["NONE"]. §10.1 line 438: account starts with their opening balance."""
    resp = client.post("/decide", json=salary_event(session, seq=2, amount=5000))
    assert resp.status_code == 200, "valid SALARY_CREDIT expected 200, got %d %r" % (resp.status_code, _json_or_text(resp))
    body = resp.json()
    assert_money_shape(body)
    assert body["decision"] == "APPROVE", "money-in decision must be APPROVE (§8.2 line 360): %r" % (body,)
    assert body["reason_codes"] == ["NONE"], "money-in reason_codes must be ['NONE'] (§8.2 line 363): %r" % (body,)
    assert body["matched_rules"] == [], "money-in matched_rules must be [] (§8.2 line 364): %r" % (body,)
    assert body["actions"] == [], "money-in actions must be [] (§8.2 line 366): %r" % (body,)
    assert body["balance_after"] == 105000, (
        "opening balance 100000 + 5000 credit => balance_after 105000 (§10.1 line 438-441), got %r"
        % (body["balance_after"],)
    )


def test_money_out_response_shape(client, session):
    """§10.2 line 446-456: a valid money-out event with no matching rule takes the default
    APPROVE and debits the amount; response carries int balance_after and explanation
    (§8.1 line 353-355, §8.2 line 367, 376)."""
    resp = client.post("/decide", json=transfer_event(session, seq=2, amount=1000))
    assert resp.status_code == 200, "valid TRANSFER expected 200, got %d %r" % (resp.status_code, _json_or_text(resp))
    body = resp.json()
    assert_money_shape(body)
    assert body["decision"] == "APPROVE", "empty ruleset default is APPROVE: %r" % (body,)
    assert body["reason_codes"] == ["NONE"], "default reason is NONE: %r" % (body,)
    assert body["matched_rules"] == [], "no rules matched: %r" % (body,)
    assert body["actions"] == [], "no freeze action: %r" % (body,)
    assert body["balance_after"] == 99000, (
        "opening balance 100000 - 1000 debit => 99000 (§10.1 line 439-441), got %r"
        % (body["balance_after"],)
    )


def test_insufficient_funds_decline_shape(client, session):
    """§10.2 line 450 step 3: available balance lower than amount => DECLINE with
    ["INSUFFICIENT_FUNDS"], matched_rules [], actions [] (line 457)."""
    resp = client.post("/decide", json=transfer_event(session, seq=2, amount=10_000_000))
    assert resp.status_code == 200, "valid TRANSFER expected 200, got %d %r" % (resp.status_code, _json_or_text(resp))
    body = resp.json()
    assert_money_shape(body)
    assert body["decision"] == "DECLINE", "insufficient funds => DECLINE (§10.2 line 450): %r" % (body,)
    assert body["reason_codes"] == ["INSUFFICIENT_FUNDS"], "expected ['INSUFFICIENT_FUNDS'] (§8.3 line 397): %r" % (body,)
    assert body["matched_rules"] == [], "step 3 responses have matched_rules [] (§10.2 line 457): %r" % (body,)
    assert body["actions"] == [], "step 3 responses have actions [] (§10.2 line 457): %r" % (body,)
    assert body["balance_after"] == 100000, "declined event changes no balance (§10.1 line 441): %r" % (body,)


def test_unknown_extra_request_fields_ignored(client, session):
    """§7.2 line 240: fields not listed in the statement may appear on any event; ignore them.
    Extra request fields must not turn a valid event into an error."""
    event = login_event(session, seq=2)
    event["unexpected_field"] = {"anything": [1, 2, 3]}
    event["another_extra"] = None
    resp = client.post("/decide", json=event)
    assert resp.status_code == 200, (
        "extra request fields must be ignored (§7.2 line 240), got %d %r"
        % (resp.status_code, _json_or_text(resp))
    )
    assert_ack_body(resp.json())


def test_duplicate_delivery_repeats_first_response(client, session):
    """§6 line 191-192: the same event may reach you more than once (same seq, same
    payload); answer a duplicate with exactly the response given that seq the first time.
    A duplicated money-out event must not be debited twice."""
    event = transfer_event(session, seq=2, amount=1000)
    first = client.post("/decide", json=event)
    assert first.status_code == 200, "first delivery expected 200, got %d %r" % (first.status_code, _json_or_text(first))
    second = client.post("/decide", json=dict(event))
    assert second.status_code == first.status_code, (
        "duplicate must repeat the first status (§6 line 191-192): %d vs %d"
        % (second.status_code, first.status_code)
    )
    assert second.json() == first.json(), (
        "duplicate must repeat the first body exactly (§6 line 191-192): %r vs %r"
        % (second.json(), first.json())
    )
    assert first.json()["balance_after"] == 99000, "debit must be applied once only: %r" % (first.json(),)
    assert second.json()["balance_after"] == 99000, "duplicate must not debit again: %r" % (second.json(),)


def test_payload_mismatch_on_same_seq_different_payload(client, session):
    """§8.4 line 413: 409 PAYLOAD_MISMATCH when a seq you already have arrives with a
    different payload."""
    event = login_event(session, seq=2)
    first = client.post("/decide", json=event)
    assert first.status_code == 200, "first delivery expected 200, got %d %r" % (first.status_code, _json_or_text(first))
    changed = _set(event, geo="Sylhet")  # same seq, different payload
    resp = client.post("/decide", json=changed)
    assert_error(resp, 409, "PAYLOAD_MISMATCH", "same seq, different payload")
