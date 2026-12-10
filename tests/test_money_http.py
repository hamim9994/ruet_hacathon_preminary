"""Black-box HTTP tests for the stateful money mechanics of the Night Watch API.

Spec: Problem Statement (ps_raw.txt) sections 6, 7, 8, 10; Rule Language
(rl_raw.txt) section 1.  These tests talk HTTP only -- no project module is
imported or modified.

Requires a running server::

    python -m uvicorn main:app --host 127.0.0.1 --port 8012 --workers 1

Run with::

    python -m pytest tests/test_money_http.py -q -s

Every test uses a unique session_id so scenarios are isolated and repeatable
against the same server process.
"""

import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

BASE = os.environ.get("NIGHT_API_BASE", "http://127.0.0.1:8012").rstrip("/")
RUN = uuid.uuid4().hex[:8]

_N = 0


def nid():
    """A session_id unique to this pytest process."""
    global _N
    _N += 1
    return "S-MONEY-%s-%02d" % (RUN, _N)


def ts(minute):
    return "2026-12-10T22:%02d:00+06:00" % minute


def ts_at(hour, minute):
    return "2026-12-10T%02d:%02d:00+06:00" % (hour, minute)


def retime(event, hour, minute):
    """Move an event to another Dhaka hour (ts must stay strictly increasing)."""
    t = ts_at(hour, minute)
    event["ts"] = t
    event["received_at"] = t
    return event


TS0 = ts(0)
NIGHT_END = "2026-12-11T04:00:00+06:00"

EVIDENCE = []


def record(label, status, body, extra=""):
    line = "EVIDENCE %-42s HTTP %s %s %s" % (label, status, json.dumps(body, sort_keys=True), extra)
    EVIDENCE.append(line)
    print(line)


# --------------------------------------------------------------------------
# rulesets.  Rule texts follow the desk's published conventions (RL 1.7) so
# the deterministic compiler can parse them.  Verified offline against
# rules.compile_ruleset before these tests were written.
# --------------------------------------------------------------------------

RULES_APPROVE = {
    "version": "T-APPROVE",
    "default": {"decision": "APPROVE", "reason": "NONE"},
    "rules": [],
}

RULES_DECLINE = {
    "version": "T-DECLINE",
    "default": {"decision": "DECLINE", "reason": "NONE"},
    "rules": [],
}

RULES_HOLD = {
    "version": "T-HOLD",
    "default": {"decision": "APPROVE", "reason": "NONE"},
    "rules": [
        {
            "id": "R-HOLD",
            "priority": 10,
            "enabled": True,
            "text": (
                "If the amount is 10000 Taka or more, hold it for the analysts "
                "as an account takeover, and keep checking the rest."
            ),
        }
    ],
}

RULES_FREEZE = {
    "version": "T-FREEZE",
    "default": {"decision": "APPROVE", "reason": "NONE"},
    "rules": [
        {
            "id": "R-FRZ",
            "priority": 10,
            "enabled": True,
            "text": (
                "If the amount is 10000 Taka or more, decline it as an account "
                "takeover, freeze the account, and don't check any further rules."
            ),
        }
    ],
}

RULES_FRAUD_PAYEE = {
    "version": "T-FRAUD-PAYEE",
    "default": {"decision": "APPROVE", "reason": "NONE"},
    "rules": [
        {
            "id": "R-CF",
            "priority": 10,
            "enabled": True,
            "text": (
                "If the payee has been confirmed as a fraudster, decline it as "
                "mule activity, and don't check any further rules."
            ),
        }
    ],
}

ACK_BODY = {
    "decision": "ACK",
    "reason_codes": ["NONE"],
    "matched_rules": [],
    "actions": [],
}


# --------------------------------------------------------------------------
# HTTP plumbing
# --------------------------------------------------------------------------


@pytest.fixture(scope="session", autouse=True)
def server_up():
    deadline = time.time() + 30
    last = None
    while time.time() < deadline:
        try:
            r = requests.get(BASE + "/health", timeout=2)
            if r.status_code == 200:
                print("server ready at %s (%s)" % (BASE, r.text))
                return
            last = "HTTP %s %s" % (r.status_code, r.text)
        except Exception as exc:  # noqa: BLE001 - report the real reason
            last = repr(exc)
        time.sleep(0.2)
    pytest.fail("server not ready at %s: %s" % (BASE, last))


def post_timed(event, timeout=20):
    started = time.monotonic()
    r = requests.post(BASE + "/decide", json=event, timeout=timeout)
    elapsed = time.monotonic() - started
    try:
        body = r.json()
    except ValueError:
        body = r.text
    return r.status_code, body, elapsed


def post(event):
    status, body, _ = post_timed(event)
    return status, body


def expect(result, *, status, decision=None, reasons=None, matched=None,
           actions=None, balance=None, money=False, label=""):
    """Assert one response contract and return its JSON body."""
    code, body = result
    detail = "[%s] HTTP %s body=%s" % (label, code, json.dumps(body, sort_keys=True))
    assert code == status, "expected HTTP %s; %s" % (status, detail)
    if isinstance(body, dict):
        if decision is not None:
            assert body.get("decision") == decision, "expected decision %r; %s" % (decision, detail)
        if reasons is not None:
            assert body.get("reason_codes") == reasons, (
                "expected reason_codes %r; %s" % (reasons, detail))
        if matched is not None:
            assert body.get("matched_rules") == matched, (
                "expected matched_rules %r; %s" % (matched, detail))
        if actions is not None:
            assert body.get("actions") == actions, "expected actions %r; %s" % (actions, detail)
        if balance is not None:
            assert body.get("balance_after") == balance, (
                "expected balance_after %r; %s" % (balance, detail))
        if money:
            assert isinstance(body.get("explanation"), str) and body.get("explanation"), (
                "expected non-empty explanation on money event; %s" % detail)
    record(label, code, body)
    return body


# --------------------------------------------------------------------------
# event builders
# --------------------------------------------------------------------------


def envelope(sid, seq, etype, minute):
    t = ts(minute)
    return {
        "session_id": sid,
        "seq": seq,
        "type": etype,
        "ts": t,
        "received_at": t,
    }


def customer(cid, **overrides):
    c = {
        "id": cid,
        "segment": "SALARIED",
        "age_band": "26-35",
        "account_age_days": 1460,
        "last_active_days": 1,
        "avg_monthly_out": 30000,
        "home_geo": "Dhaka",
    }
    c.update(overrides)
    return c


def account(aid, cid, balance):
    return {"account_id": aid, "customer_id": cid, "balance": balance}


def start_event(sid, accounts, rules, hold_capacity=5, gap_timeout_ms=1500):
    e = envelope(sid, 1, "SESSION_START", 0)
    e["config"] = {
        "night_start": TS0,
        "night_end": NIGHT_END,
        "hold_capacity_per_hour": hold_capacity,
        "gap_timeout_ms": gap_timeout_ms,
        "accounts": accounts,
        "rules": rules,
    }
    return e


def transfer(sid, seq, minute, aid, cid, amount, rail="NPSB",
             cp_acc="X-771", first_seen=None):
    e = envelope(sid, seq, "TRANSFER", minute)
    e.update({
        "customer": customer(cid),
        "account_id": aid,
        "amount": amount,
        "rail": rail,
        "device_id": "D-ff02",
        "geo": "Dhaka",
        "counterparty": {
            "account_id": cp_acc,
            "bank": "Eastern Bank",
            "name": "Rakib Traders",
            "first_seen": first_seen,
        },
    })
    return e


def mfs_cashout(sid, seq, minute, aid, cid, amount):
    e = envelope(sid, seq, "MFS_CASHOUT", minute)
    e.update({
        "customer": customer(cid),
        "account_id": aid,
        "amount": amount,
        "agent_id": "AG-11",
        "geo": "Dhaka",
    })
    return e


def salary(sid, seq, minute, aid, cid, amount):
    e = envelope(sid, seq, "SALARY_CREDIT", minute)
    e.update({
        "customer": customer(cid),
        "account_id": aid,
        "amount": amount,
        "source": "ACME Payroll",
    })
    return e


def remittance(sid, seq, minute, aid, cid, amount):
    e = envelope(sid, seq, "REMITTANCE_IN", minute)
    e.update({
        "customer": customer(cid),
        "account_id": aid,
        "amount": amount,
        "source_country": "UAE",
    })
    return e


def login(sid, seq, minute, cid, success=True):
    e = envelope(sid, seq, "LOGIN", minute)
    e.update({
        "customer": customer(cid),
        "device_id": "D-ff02",
        "geo": "Dhaka",
        "success": success,
    })
    return e


def analyst_verdict(sid, seq, minute, ref_seq, verdict):
    e = envelope(sid, seq, "ANALYST_VERDICT", minute)
    e.update({"ref_seq": ref_seq, "verdict": verdict})
    return e


def rules_update(sid, seq, minute, rules):
    e = envelope(sid, seq, "RULES_UPDATE", minute)
    e["rules"] = rules
    return e


def session_end(sid, seq, minute):
    return envelope(sid, seq, "SESSION_END", minute)


def open_night(sid, accounts, rules, hold_capacity=5):
    result = post(start_event(sid, accounts, rules, hold_capacity=hold_capacity))
    expect(result, status=200, decision="ACK", reasons=["NONE"], matched=[],
           actions=[], label=sid + " seq1 SESSION_START")
    return result


# --------------------------------------------------------------------------
# 1. money in (+ frozen account)    PS 10.1, 10.2 step 1-2, 10.5
# --------------------------------------------------------------------------


def test_01_money_in_and_frozen_account():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 50000)], RULES_APPROVE)

    expect(post(salary(sid, 2, 1, "A-113", "C-113", 5000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=55000, money=True, label="SALARY_CREDIT +5000")

    expect(post(remittance(sid, 3, 2, "A-113", "C-113", 2500)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=57500, money=True, label="REMITTANCE_IN +2500")

    # Switch the live ruleset to a DECLINE+freeze rule (amount >= 10000).
    expect(post(rules_update(sid, 4, 3, RULES_FREEZE)),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="RULES_UPDATE freeze ruleset")

    expect(post(transfer(sid, 5, 4, "A-113", "C-113", 20000)),
           status=200, decision="DECLINE", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-FRZ"],
           actions=[{"type": "FREEZE", "account_id": "A-113"}],
           balance=57500, money=True, label="TRANSFER 20000 -> FREEZE")

    # PS 10.1: money coming in is always credited, even into a frozen account.
    expect(post(salary(sid, 6, 5, "A-113", "C-113", 1000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=58500, money=True,
           label="SALARY_CREDIT into frozen account")

    # PS 10.2 step 2 / PS 10.5: every later money-out from a frozen account.
    expect(post(mfs_cashout(sid, 7, 6, "A-113", "C-113", 100)),
           status=200, decision="DECLINE", reasons=["ACCOUNT_FROZEN"], matched=[],
           actions=[], balance=58500, money=True,
           label="MFS_CASHOUT from frozen account")

    # Frozen check (step 2) precedes the funds check (step 3).
    expect(post(transfer(sid, 8, 7, "A-113", "C-113", 100000)),
           status=200, decision="DECLINE", reasons=["ACCOUNT_FROZEN"], matched=[],
           actions=[], balance=58500, money=True,
           label="TRANSFER 100000 from frozen+short account")

    # PS 10.5: a freeze lasts for the rest of the night and cannot be undone.
    expect(post(rules_update(sid, 9, 8, RULES_APPROVE)),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="RULES_UPDATE back to APPROVE")
    expect(post(transfer(sid, 10, 9, "A-113", "C-113", 100)),
           status=200, decision="DECLINE", reasons=["ACCOUNT_FROZEN"], matched=[],
           actions=[], balance=58500, money=True,
           label="TRANSFER after unfreeze attempt stays ACCOUNT_FROZEN")


# --------------------------------------------------------------------------
# 2. INSUFFICIENT_FUNDS    PS 10.2 step 3
# --------------------------------------------------------------------------


def test_02_insufficient_funds():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 5000)], RULES_APPROVE)

    expect(post(mfs_cashout(sid, 2, 1, "A-113", "C-113", 5001)),
           status=200, decision="DECLINE", reasons=["INSUFFICIENT_FUNDS"],
           matched=[], actions=[], balance=5000, money=True,
           label="MFS_CASHOUT 5001 > available 5000")

    # Decline changed no money: a later credit proves the balance is untouched.
    expect(post(salary(sid, 3, 2, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=5001, money=True,
           label="SALARY_CREDIT after declined debit")


# --------------------------------------------------------------------------
# 4. HOLD + ANALYST_VERDICT capture / release    PS 10.1, 10.2 step 5-7, 10.4
# --------------------------------------------------------------------------


def test_04_hold_then_legit_verdict_captures():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 50000)], RULES_HOLD,
               hold_capacity=5)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 10000)),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=40000, money=True,
           label="TRANSFER 10000 -> HOLD (reserved)")

    expect(post(salary(sid, 3, 2, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=40001, money=True,
           label="available while hold open")

    expect(post(analyst_verdict(sid, 4, 3, 2, "LEGIT")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="ANALYST_VERDICT LEGIT ref 2")

    # 10.4: LEGIT turns the reservation into a final debit (captured).
    expect(post(salary(sid, 5, 4, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=40002, money=True,
           label="available after LEGIT captured hold "
                 "(release would leave 50002)")


def test_05_hold_then_fraud_verdict_releases():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 50000)], RULES_HOLD,
               hold_capacity=5)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 10000)),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=40000, money=True,
           label="TRANSFER 10000 -> HOLD (reserved)")

    expect(post(salary(sid, 3, 2, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=40001, money=True,
           label="available while hold open")

    expect(post(analyst_verdict(sid, 4, 3, 2, "FRAUD")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="ANALYST_VERDICT FRAUD ref 2")

    # 10.4: FRAUD returns the reserved amount to the sender (released).
    expect(post(salary(sid, 5, 4, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=50002, money=True,
           label="available after FRAUD released hold")


# --------------------------------------------------------------------------
# 5. HOLD_CAPACITY_EXCEEDED    PS 10.2 step 5, 10.3
# --------------------------------------------------------------------------


def test_06_hold_capacity_exceeded():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 50000)], RULES_HOLD,
               hold_capacity=1)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 10000)),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=40000, money=True,
           label="first HOLD in hour 22")

    # Same Dhaka hour (22:xx), capacity already used -> APPROVE, reason
    # replaced by the system code, matched_rules unchanged.
    expect(post(transfer(sid, 3, 2, "A-113", "C-113", 10000)),
           status=200, decision="APPROVE",
           reasons=["HOLD_CAPACITY_EXCEEDED"], matched=["R-HOLD"],
           actions=[], balance=30000, money=True,
           label="second HOLD -> HOLD_CAPACITY_EXCEEDED")


# --------------------------------------------------------------------------
# 7. INTERNAL transfer credit    PS 10.1
# --------------------------------------------------------------------------


def test_07_internal_transfer_credits_receiver():
    sid = nid()
    open_night(sid, [
        account("A-113", "C-113", 80000),
        account("A-200", "C-200", 10000),
    ], RULES_APPROVE)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 5000,
                         rail="INTERNAL", cp_acc="A-200")),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=75000, money=True,
           label="INTERNAL TRANSFER 5000 to A-200")

    # A later event on the receiving account reveals its credited balance.
    expect(post(salary(sid, 3, 2, "A-200", "C-200", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=15001, money=True,
           label="receiver A-200 balance = 10000 + 5000 + 1")


# --------------------------------------------------------------------------
# 8. duplicate replay after RULES_UPDATE + PAYLOAD_MISMATCH    PS 6, 8.4
# --------------------------------------------------------------------------


def test_08_duplicate_replays_stored_response_after_rules_update():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_APPROVE)

    ev2 = transfer(sid, 2, 1, "A-113", "C-113", 1000)
    first = expect(post(ev2), status=200, decision="APPROVE", reasons=["NONE"],
                   matched=[], actions=[], balance=99000, money=True,
                   label="seq2 TRANSFER 1000 under APPROVE default")

    expect(post(rules_update(sid, 3, 2, RULES_DECLINE)),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="RULES_UPDATE -> DECLINE default")

    replayed = post(ev2)
    expect(replayed, status=200, label="duplicate seq2 replayed")
    assert replayed[1] == first, (
        "duplicate seq2 must replay the exact stored response, not re-evaluate; "
        "first=%s replay=%s" % (json.dumps(first, sort_keys=True),
                                json.dumps(replayed[1], sort_keys=True)))

    # The new ruleset is live for new events (re-evaluation would say DECLINE).
    expect(post(transfer(sid, 4, 3, "A-113", "C-113", 500)),
           status=200, decision="DECLINE", reasons=["NONE"], matched=[],
           actions=[], balance=99000, money=True,
           label="seq4 new event under DECLINE default")


def test_09_duplicate_same_seq_different_payload_is_409():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_APPROVE)

    ev2 = transfer(sid, 2, 1, "A-113", "C-113", 1000)
    expect(post(ev2), status=200, decision="APPROVE", reasons=["NONE"],
           matched=[], actions=[], balance=99000, money=True,
           label="seq2 TRANSFER 1000")

    changed = json.loads(json.dumps(ev2))
    changed["amount"] = 2000
    code, body = post(changed)
    assert code == 409, "expected HTTP 409, got %s body=%s" % (code, json.dumps(body))
    assert body == {"error": "PAYLOAD_MISMATCH"}, (
        "expected 409 {'error':'PAYLOAD_MISMATCH'}, got %s" % json.dumps(body))
    record("seq2 again with amount 2000", code, body)


# --------------------------------------------------------------------------
# 9. out of order    PS 6, 6.2
# --------------------------------------------------------------------------


def test_10_out_of_order_within_gap_keeps_correct_answer():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_APPROVE)

    ev2 = transfer(sid, 2, 1, "A-113", "C-113", 5000)
    ev3 = transfer(sid, 3, 2, "A-113", "C-113", 1000)

    with ThreadPoolExecutor(max_workers=2) as pool:
        f3 = pool.submit(post_timed, ev3)
        time.sleep(0.35)  # let seq3 open the hole before seq2 arrives
        r2 = post(ev2)
        status3, body3, elapsed3 = f3.result(timeout=20)

    expect(r2, status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=95000, money=True, label="seq2 after seq3")

    assert status3 == 200, "seq3 expected HTTP 200, got %s body=%s" % (
        status3, json.dumps(body3, sort_keys=True))
    assert body3.get("decision") == "APPROVE", (
        "seq3 expected APPROVE, got %s" % json.dumps(body3, sort_keys=True))
    assert body3.get("balance_after") == 94000, (
        "seq3 balance_after must include seq2's 5000 debit: expected 94000, got %s"
        % json.dumps(body3, sort_keys=True))
    record("seq3 delivered before seq2 (OOO within gap)", status3, body3,
           "elapsed=%.2fs" % elapsed3)


def test_11_hole_not_silently_skipped_and_late_copy_is_stale():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_APPROVE)

    # seq2 is missing; seq3 must wait for the gap instead of being accepted
    # instantly, then the night gives seq2's slot up (PS 6.2 gap timeout).
    status3, body3, elapsed3 = post_timed(
        transfer(sid, 3, 2, "A-113", "C-113", 1000))
    assert status3 == 200, "seq3 expected HTTP 200, got %s body=%s" % (
        status3, json.dumps(body3, sort_keys=True))
    record("seq3 with seq2 missing (hole)", status3, body3,
           "elapsed=%.2fs" % elapsed3)
    assert elapsed3 >= 1.0, (
        "seq3 with a missing seq2 was answered after only %.2fs; the 1500 ms gap "
        "timeout (PS 6.2) must be waited out before seq2's slot is given up"
        % elapsed3)

    expect((status3, body3), status=200, decision="APPROVE", reasons=["NONE"],
           matched=[], actions=[], balance=99000, money=True,
           label="seq3 answered after gap abandonment")

    # A late copy of the abandoned event is after the night moved past seq2.
    code2, body2 = post(transfer(sid, 2, 1, "A-113", "C-113", 5000))
    assert code2 == 409, "late seq2 expected HTTP 409, got %s body=%s" % (
        code2, json.dumps(body2, sort_keys=True))
    assert body2 == {"error": "STALE_SEQ"}, (
        "expected 409 {'error':'STALE_SEQ'} for a late copy of a given-up seq, "
        "got %s" % json.dumps(body2))
    record("late seq2 after its slot was given up", code2, body2)


# --------------------------------------------------------------------------
# 10. non-money ACK / SESSION_END    PS 8.2
# --------------------------------------------------------------------------


def test_12_non_money_and_session_end_ack():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_APPROVE)

    expect(post(login(sid, 2, 1, "C-113")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="LOGIN ACK")

    # seq4 with seq3 missing is not silently accepted: it must wait out the
    # gap before seq3's slot is given up (PS 6.2).
    status, body, elapsed = post_timed(login(sid, 4, 3, "C-113"))
    assert status == 200, "seq4 expected HTTP 200 after gap handling, got %s %s" % (
        status, json.dumps(body, sort_keys=True))
    assert elapsed >= 1.0, (
        "seq4 (ahead of the processed prefix) was accepted after only %.2fs; "
        "missing slots must be waited out for gap_timeout_ms (PS 6.2)" % elapsed)
    record("seq4 beyond processed prefix", status, body, "elapsed=%.2fs" % elapsed)

    expect(post(session_end(sid, 5, 4)),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="SESSION_END ACK")


# --------------------------------------------------------------------------
# extra ledger boundaries and consequences
# --------------------------------------------------------------------------


def test_13_insufficient_funds_boundary_and_after_hold():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 5000)], RULES_APPROVE)

    # PS 10.2 step 3: "available balance lower than amount" -- equal is enough.
    expect(post(mfs_cashout(sid, 2, 1, "A-113", "C-113", 5000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=0, money=True,
           label="spend exactly the opening balance")
    expect(post(mfs_cashout(sid, 3, 2, "A-113", "C-113", 1)),
           status=200, decision="DECLINE", reasons=["INSUFFICIENT_FUNDS"],
           matched=[], actions=[], balance=0, money=True,
           label="1 Taka against a zero balance")

    sid2 = nid()
    open_night(sid2, [account("A-113", "C-113", 50000)], RULES_HOLD,
               hold_capacity=5)
    expect(post(transfer(sid2, 2, 1, "A-113", "C-113", 40000)),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=10000, money=True,
           label="HOLD 40000 reserves the funds")
    # Funds check (step 3) runs before the rule engine (step 4): the HOLD rule
    # would match 20000, but the available balance is only 10000.
    expect(post(transfer(sid2, 3, 2, "A-113", "C-113", 20000)),
           status=200, decision="DECLINE", reasons=["INSUFFICIENT_FUNDS"],
           matched=[], actions=[], balance=10000, money=True,
           label="funds check after a hold; INSUFFICIENT_FUNDS before rules")


def test_14_hold_capacity_never_returns_and_resets_by_dhaka_hour():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_HOLD,
               hold_capacity=1)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 10000)),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=90000, money=True,
           label="hour 22: first HOLD uses the hour's capacity")

    expect(post(analyst_verdict(sid, 3, 2, 2, "FRAUD")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="resolve the hold with FRAUD")

    # PS 10.3: capacity never comes back during that hour.
    expect(post(transfer(sid, 4, 30, "A-113", "C-113", 10000)),
           status=200, decision="APPROVE",
           reasons=["HOLD_CAPACITY_EXCEEDED"], matched=["R-HOLD"],
           actions=[], balance=90000, money=True,
           label="hour 22: second HOLD stays over capacity after a verdict")

    # PS 10.3: capacity is counted per hour of the held event's Dhaka clock.
    hour23 = retime(transfer(sid, 5, 1, "A-113", "C-113", 10000), 23, 1)
    expect(post(hour23),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=80000, money=True,
           label="hour 23: capacity is fresh again")


def test_15_internal_hold_credits_receiver_only_on_legit():
    sid = nid()
    open_night(sid, [
        account("A-113", "C-113", 80000),
        account("A-200", "C-200", 10000),
    ], RULES_HOLD, hold_capacity=5)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 15000,
                         rail="INTERNAL", cp_acc="A-200")),
           status=200, decision="HOLD", reasons=["ACCOUNT_TAKEOVER"],
           matched=["R-HOLD"], actions=[], balance=65000, money=True,
           label="INTERNAL 15000 -> HOLD")

    # PS 10.1: a held internal transfer credits the receiver only on LEGIT.
    expect(post(salary(sid, 3, 2, "A-200", "C-200", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=10001, money=True,
           label="receiver not credited while the internal transfer is held")

    expect(post(analyst_verdict(sid, 4, 3, 2, "LEGIT")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="ANALYST_VERDICT LEGIT on the internal hold")

    expect(post(salary(sid, 5, 4, "A-200", "C-200", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=25002, money=True,
           label="receiver credited 15000 on LEGIT (10000+1+15000+1)")


def test_16_verdict_on_non_hold_has_no_money_effect():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 50000)], RULES_APPROVE)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 1000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=49000, money=True, label="plain APPROVE")

    expect(post(analyst_verdict(sid, 3, 2, 2, "FRAUD")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="FRAUD verdict on an APPROVED event")
    expect(post(salary(sid, 4, 3, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=49001, money=True,
           label="no money effect from verdict on a non-HOLD (PS 10.4)")

    expect(post(analyst_verdict(sid, 5, 4, 99, "LEGIT")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="verdict for a seq that was never processed")
    expect(post(salary(sid, 6, 5, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=49002, money=True,
           label="no money effect from a verdict on a missing ref (PS 10.4)")


def test_17_sessions_are_isolated():
    sid_a = nid()
    sid_b = nid()
    open_night(sid_a, [account("A-113", "C-113", 10000)], RULES_APPROVE)
    open_night(sid_b, [account("A-113", "C-113", 20000)], RULES_APPROVE)

    expect(post(transfer(sid_a, 2, 1, "A-113", "C-113", 1000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=9000, money=True, label="session A balance")
    expect(post(transfer(sid_b, 2, 1, "A-113", "C-113", 1000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=19000, money=True, label="session B balance")
    expect(post(transfer(sid_a, 3, 2, "A-113", "C-113", 1000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=8000, money=True, label="session A again")
    expect(post(transfer(sid_b, 3, 2, "A-113", "C-113", 1000)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=18000, money=True, label="session B again")


def test_18_concurrent_events_serialise_in_seq_order():
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_APPROVE)

    events = {seq: transfer(sid, seq, seq - 1, "A-113", "C-113", 1000)
              for seq in (2, 3, 4, 5)}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {seq: pool.submit(post, ev) for seq, ev in events.items()}
        results = {}
        for seq, fut in futures.items():
            results[seq] = fut.result(timeout=20)

    for seq in (2, 3, 4, 5):
        expect(results[seq], status=200, decision="APPROVE",
               reasons=["NONE"], matched=[], actions=[],
               balance=100000 - 1000 * (seq - 1), money=True,
               label="concurrent batch seq%d" % seq)

    expect(post(salary(sid, 6, 5, "A-113", "C-113", 1)),
           status=200, decision="APPROVE", reasons=["NONE"], matched=[],
           actions=[], balance=96001, money=True,
           label="ledger after concurrent batch")


def test_19_fraud_verdict_marks_payee_for_later_transfers():
    """PS 10.4: a FRAUD verdict on a TRANSFER marks its payee a fraudster,
    whatever was decided about that transfer, and later transfers see it."""
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 100000)], RULES_FRAUD_PAYEE)

    body2 = expect(post(transfer(sid, 2, 1, "A-113", "C-113", 1000,
                                 cp_acc="X-771")),
                   status=200, decision="APPROVE", reasons=["NONE"],
                   matched=[], actions=[], balance=99000, money=True,
                   label="first transfer to X-771 (payee not known)")
    assert body2.get("facts", {}).get("counterparty.confirmed_fraud") is False, (
        "expected echoed fact counterparty.confirmed_fraud=false; got %s"
        % json.dumps(body2, sort_keys=True))

    expect(post(analyst_verdict(sid, 3, 2, 2, "FRAUD")),
           status=200, decision="ACK", reasons=["NONE"], matched=[], actions=[],
           label="FRAUD verdict on the APPROVED transfer")

    body4 = expect(post(transfer(sid, 4, 3, "A-113", "C-113", 1000,
                                 cp_acc="X-771")),
                   status=200, decision="DECLINE", reasons=["MULE_ACTIVITY"],
                   matched=["R-CF"], actions=[], balance=99000, money=True,
                   label="second transfer to the now-confirmed fraudster")
    assert body4.get("facts", {}).get("counterparty.confirmed_fraud") is True, (
        "expected echoed fact counterparty.confirmed_fraud=true; got %s"
        % json.dumps(body4, sort_keys=True))


def test_20_hold_capacity_zero_downgrades_hold():
    """PS 10.3: at most hold_capacity_per_hour holds per hour, so 0 means no
    HOLD can survive; step 5 turns it into APPROVE."""
    sid = nid()
    open_night(sid, [account("A-113", "C-113", 50000)], RULES_HOLD,
               hold_capacity=0)

    expect(post(transfer(sid, 2, 1, "A-113", "C-113", 10000)),
           status=200, decision="APPROVE",
           reasons=["HOLD_CAPACITY_EXCEEDED"], matched=["R-HOLD"],
           actions=[], balance=40000, money=True,
           label="HOLD with hold_capacity_per_hour=0")


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q", "-s"]))
