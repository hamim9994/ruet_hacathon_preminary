"""Fact and feature computation for the rule engine (RL 1.5, 1.6, 2)."""

import math
from datetime import datetime, timezone, timedelta

from config import MONEY_OUT_TYPES

OUT_TYPES = ("TRANSFER", "MFS_CASHOUT", "CARD_TXN", "BILL_PAY")


def _path(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False, None
        cur = cur[part]
    if cur is None:
        return False, None
    return True, cur


def _ts(value):
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def _type_key(value):
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, (int, float)):
        return ("num", float(value))
    if isinstance(value, str):
        return ("str", value)
    return ("other", repr(value))


# name -> (kind, types, key, field, window, include_current, filter)
FEATURES = {
    "f.agents_90m": ("distinct", ("MFS_CASHOUT",), "account_id", "agent_id", 90, True, None),
    "f.bills_20m": ("count", ("BILL_PAY",), "account_id", None, 20, False, None),
    "f.card_30m": ("count", ("CARD_TXN",), "card_id", None, 30, False, None),
    "f.card_cnt_5m": ("count", ("CARD_TXN",), "card_id", None, 5, False, None),
    "f.card_count_10m": ("count", ("CARD_TXN",), "card_id", None, 10, False, None),
    "f.card_max_120m": ("max", ("CARD_TXN",), "card_id", "amount", 120, True, None),
    "f.card_max_30m": ("max", ("CARD_TXN",), "card_id", "amount", 30, False, None),
    "f.card_txn_15m": ("count", ("CARD_TXN",), "card_id", None, 15, False, None),
    "f.cash_count_60m": ("count", ("MFS_CASHOUT",), "customer.id", None, 60, False, None),
    "f.cash_max_45m": ("max", ("MFS_CASHOUT",), "account_id", "amount", 45, False, None),
    "f.cashouts_10m": ("count", ("MFS_CASHOUT",), "account_id", None, 10, False, None),
    "f.cp_senders_30m": ("distinct", ("TRANSFER",), "counterparty.account_id", "account_id", 30, True, None),
    "f.cust_amt_60m": ("sum", ("TRANSFER", "LOGIN"), "customer.id", "amount", 60, False, None),
    "f.dev_big_60m": ("count", ("TRANSFER", "MFS_CASHOUT"), "device_id", None, 60, False, ("amount_gte", 10000)),
    "f.dev_fail_30m": ("count", ("LOGIN",), "device_id", None, 30, False, ("success_false", None)),
    "f.dev_people_60m": ("distinct", ("LOGIN", "TRANSFER"), "device_id", "customer.id", 60, False, None),
    "f.devices_60m": ("distinct", ("LOGIN",), "customer.id", "device_id", 60, False, None),
    "f.failed_25m": ("count", ("LOGIN",), "customer.id", None, 25, False, ("success_false", None)),
    "f.failed_logins_20m": ("count", ("LOGIN",), "customer.id", None, 20, False, ("success_false", None)),
    "f.failed_logins_30m": ("count", ("LOGIN",), "customer.id", None, 30, False, ("success_false", None)),
    "f.failed_logins_45m": ("count", ("LOGIN",), "customer.id", None, 45, False, ("success_false", None)),
    "f.failed_logins_60m": ("count", ("LOGIN",), "customer.id", None, 60, False, ("success_false", None)),
    "f.last_memo": ("latest", ("TRANSFER",), "account_id", "memo", None, False, None),
    "f.last_out_memo": ("latest", ("TRANSFER", "MFS_CASHOUT"), "account_id", "memo", None, False, None),
    "f.last_reset_method": ("latest", ("PASSWORD_RESET",), "customer.id", "method", None, False, None),
    "f.mins_since_device_change": ("mins", ("DEVICE_CHANGE",), "customer.id", None, None, False, None),
    "f.mins_since_fail": ("mins", ("LOGIN",), "customer.id", None, None, False, ("success_false", None)),
    "f.mins_since_login": ("mins", ("LOGIN",), "customer.id", None, None, False, ("success_true", None)),
    "f.mins_since_out": ("mins", OUT_TYPES, "account_id", None, None, False, None),
    "f.mins_since_reset": ("mins", ("PASSWORD_RESET",), "customer.id", None, None, False, None),
    "f.mins_since_sim_swap": ("mins", ("SIM_SWAP",), "customer.id", None, None, False, None),
    "f.new_device": ("latest", ("DEVICE_CHANGE",), "customer.id", "new_device_id", None, False, None),
    "f.out_cnt_60m": ("count", OUT_TYPES, "account_id", None, 60, False, None),
    "f.out_count_10m": ("count", OUT_TYPES, "account_id", None, 10, False, None),
    "f.out_count_15m": ("count", OUT_TYPES, "account_id", None, 15, False, None),
    "f.out_count_20m": ("count", OUT_TYPES, "account_id", None, 20, False, None),
    "f.out_count_25m": ("count", OUT_TYPES, "account_id", None, 25, False, None),
    "f.out_count_30m": ("count", OUT_TYPES, "account_id", None, 30, False, None),
    "f.out_new_sum_90m": ("sum", ("TRANSFER",), "account_id", "amount", 90, False, ("first_seen_null", None)),
    "f.out_sum_30m_inc": ("sum", OUT_TYPES, "account_id", "amount", 30, True, None),
    "f.out_sum_15m": ("sum", OUT_TYPES, "account_id", "amount", 15, False, None),
    "f.out_sum_30m": ("sum", OUT_TYPES, "account_id", "amount", 30, False, None),
    "f.out_sum_60m": ("sum", OUT_TYPES, "account_id", "amount", 60, False, None),
    "f.out_sum_90m": ("sum", OUT_TYPES, "account_id", "amount", 90, False, None),
    "f.payers_60m": ("distinct", ("TRANSFER",), "counterparty.account_id", "account_id", 60, False, None),
    "f.senders_15m": ("distinct", ("TRANSFER",), "counterparty.account_id", "account_id", 15, True, None),
    "f.senders_to_cp_60m": ("distinct", ("TRANSFER",), "counterparty.account_id", "account_id", 60, True, None),
    "f.small_card_10m": ("count", ("CARD_TXN",), "card_id", None, 10, False, ("amount_lte", 100)),
    "f.tr_max_60m": ("max", ("TRANSFER",), "account_id", "amount", 60, False, None),
}


def _filter_ok(ev, spec):
    if not spec:
        return True
    kind, arg = spec
    if kind == "success_false":
        return ev.get("success") is False
    if kind == "success_true":
        return ev.get("success") is True
    if kind == "amount_gte":
        a = ev.get("amount")
        return isinstance(a, int) and not isinstance(a, bool) and a >= arg
    if kind == "amount_lte":
        a = ev.get("amount")
        return isinstance(a, int) and not isinstance(a, bool) and a <= arg
    if kind == "first_seen_null":
        ok, fs = _path(ev, "counterparty.first_seen")
        return fs is None
    return True


def compute_feature(name, event, history):
    """Return (present, value) for a feature keyword."""
    spec = FEATURES.get(name)
    if spec is None:
        return False, None
    kind, types, key, field, window, include, filt = spec

    ok, cur_key = _path(event, key)
    if not ok or cur_key is None:
        return False, None

    ok, cur_ts = _path(event, "ts")
    t = _ts(cur_ts) if ok else None
    if t is None:
        return False, None

    matches = []
    for ev in history:
        if ev.get("type") not in types:
            continue
        ok, k = _path(ev, key)
        if not ok or k is None or _type_key(k) != _type_key(cur_key):
            continue
        if window is not None:
            ok, ets = _path(ev, "ts")
            et = _ts(ets) if ok else None
            if et is None:
                continue
            delta = (t - et).total_seconds()
            if delta < -0.001 or delta > window * 60 + 0.001:
                continue
        if not _filter_ok(ev, filt):
            continue
        matches.append(ev)

    if include and event.get("type") in types and _filter_ok(event, filt):
        matches.append(event)

    if kind == "count":
        return True, len(matches)
    if kind == "sum":
        total = 0
        for ev in matches:
            ok, a = _path(ev, field)
            if ok and isinstance(a, (int, float)) and not isinstance(a, bool):
                total += a
        return True, total
    if kind == "max":
        best = None
        for ev in matches:
            ok, a = _path(ev, field)
            if ok and isinstance(a, (int, float)) and not isinstance(a, bool):
                best = a if best is None else max(best, a)
        if best is None:
            return False, None
        return True, best
    if kind == "distinct":
        return True, len({_type_key(v) for v in
                         (_path(ev, field)[1] for ev in matches) if v is not None})
    if kind in ("mins", "latest"):
        best_ev, best_t = None, None
        for ev in matches:
            ok, ets = _path(ev, "ts")
            et = _ts(ets) if ok else None
            if et is None:
                continue
            if best_t is None or et > best_t:
                best_ev, best_t = ev, et
        if best_ev is None:
            return False, None
        if kind == "mins":
            return True, int(math.floor((t - best_t).total_seconds() / 60.0))
        ok, v = _path(best_ev, field)
        return (True, v) if ok else (False, None)
    return False, None


class Facts:
    """Resolves any fact name for one event."""

    def __init__(self, event, history, available_balance=None, confirmed_fraud=None):
        self.event = event
        self.history = history
        self.available_balance = available_balance
        self.confirmed_fraud = confirmed_fraud or set()
        self._cache = {}

    def get(self, name):
        if name in self._cache:
            return self._cache[name]
        val = self._resolve(name)
        self._cache[name] = val
        return val

    def _resolve(self, name):
        ev = self.event
        if not name:
            return False, None
        if name.startswith("event."):
            return _path(ev, name[6:])
        if name == "account.balance":
            if ev.get("type") not in MONEY_OUT_TYPES:
                return False, None
            if self.available_balance is None:
                return False, None
            return True, self.available_balance
        if name == "txn.hour":
            if ev.get("type") not in MONEY_OUT_TYPES:
                return False, None
            t = _ts(ev.get("ts"))
            return (True, t.hour) if t else (False, None)
        if name == "txn.geo_is_home":
            ok, geo = _path(ev, "geo")
            if not ok:
                return False, None
            ok2, home = _path(ev, "customer.home_geo")
            if not ok2:
                return False, None
            return True, geo == home
        if name == "txn.amount_pct_of_monthly_avg":
            if ev.get("type") not in MONEY_OUT_TYPES:
                return False, None
            ok, amount = _path(ev, "amount")
            ok2, avg = _path(ev, "customer.avg_monthly_out")
            if not ok or not ok2:
                return False, None
            try:
                return True, int(math.floor(amount * 100 / max(1, avg)))
            except Exception:
                return False, None
        if name == "counterparty.is_new":
            if ev.get("type") != "TRANSFER":
                return False, None
            cp = ev.get("counterparty")
            if not isinstance(cp, dict) or "first_seen" not in cp:
                return False, None
            return True, cp["first_seen"] is None
        if name == "counterparty.first_seen_days":
            if ev.get("type") != "TRANSFER":
                return False, None
            ok, fs = _path(ev, "counterparty.first_seen")
            if not ok or fs is None:
                return False, None
            t = _ts(ev.get("ts"))
            try:
                d1 = datetime.strptime(fs, "%Y-%m-%d").date()
            except Exception:
                return False, None
            if t is None:
                return False, None
            return True, (t.date() - d1).days
        if name == "counterparty.confirmed_fraud":
            if ev.get("type") != "TRANSFER":
                return False, None
            ok, cp = _path(ev, "counterparty.account_id")
            if not ok:
                return False, None
            return True, _type_key(cp) in self.confirmed_fraud
        if name == "counterparty.mins_since_beneficiary_add":
            if ev.get("type") != "TRANSFER":
                return False, None
            ok, cp = _path(ev, "counterparty.account_id")
            if not ok:
                return False, None
            t = _ts(ev.get("ts"))
            if t is None:
                return False, None
            best = None
            for h in self.history:
                if h.get("type") != "BENEFICIARY_ADD":
                    continue
                okb, bcp = _path(h, "beneficiary.account_id")
                if not okb or _type_key(bcp) != _type_key(cp):
                    continue
                ht = _ts(h.get("ts"))
                if ht is None or ht > t:
                    continue
                if best is None or ht > best:
                    best = ht
            if best is None:
                return False, None
            return True, int(math.floor((t - best).total_seconds() / 60.0))
        if name in FEATURES:
            return compute_feature(name, ev, self.history)
        return False, None
