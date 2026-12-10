import re
from datetime import datetime

from config import (
    EVENT_TYPES,
    MONEY_EVENT_TYPES,
    CUSTOMER_SEGMENTS,
    AGE_BANDS,
    RAILS,
    ENTRY_MODES,
    VERDICTS,
)


TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+06:00$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def is_str(v):
    return isinstance(v, str)


def parse_ts(v):
    if not isinstance(v, str) or not TS_RE.match(v):
        return None
    try:
        datetime.fromisoformat(v)
    except ValueError:
        return None
    return v


def missing(v):
    return v is None


def validate_customer(c):
    if not isinstance(c, dict):
        return "INVALID_FIELD"
    required = ["id", "segment", "age_band", "account_age_days", "last_active_days", "avg_monthly_out", "home_geo"]
    for k in required:
        if k not in c or c.get(k) is None:
            return "MISSING_FIELD"
    if not is_str(c["id"]):
        return "INVALID_FIELD"
    if c["segment"] not in CUSTOMER_SEGMENTS:
        return "INVALID_FIELD"
    if c["age_band"] not in AGE_BANDS:
        return "INVALID_FIELD"
    if not is_int(c["account_age_days"]) or c["account_age_days"] < 0:
        return "INVALID_FIELD"
    if not is_int(c["last_active_days"]) or c["last_active_days"] < 0:
        return "INVALID_FIELD"
    if not is_int(c["avg_monthly_out"]):
        return "INVALID_FIELD"
    if c["avg_monthly_out"] < 0:
        return "INVALID_FIELD"
    if not is_str(c["home_geo"]):
        return "INVALID_FIELD"
    return None


def validate_counterparty(cp):
    if not isinstance(cp, dict):
        return "INVALID_FIELD"
    for k in ["account_id", "bank", "name", "first_seen"]:
        if k not in cp:
            return "MISSING_FIELD"
    if cp["account_id"] is None or not is_str(cp["account_id"]):
        return "MISSING_FIELD" if cp["account_id"] is None else "INVALID_FIELD"
    if cp["bank"] is None or not is_str(cp["bank"]):
        return "MISSING_FIELD" if cp["bank"] is None else "INVALID_FIELD"
    if cp["name"] is None or not is_str(cp["name"]):
        return "MISSING_FIELD" if cp["name"] is None else "INVALID_FIELD"
    fs = cp["first_seen"]
    if fs is not None:
        if not is_str(fs) or not DATE_RE.match(fs):
            return "INVALID_FIELD"
    return None


def validate_beneficiary(b):
    if not isinstance(b, dict):
        return "INVALID_FIELD"
    for k in ["account_id", "bank", "name"]:
        if k not in b or b.get(k) is None:
            return "MISSING_FIELD"
    for k in ["account_id", "bank", "name"]:
        if not is_str(b[k]):
            return "INVALID_FIELD"
    return None


def validate_merchant(m):
    if not isinstance(m, dict):
        return "INVALID_FIELD"
    for k in ["id", "category", "country"]:
        if k not in m or m.get(k) is None:
            return "MISSING_FIELD"
    for k in ["id", "category", "country"]:
        if not is_str(m[k]):
            return "INVALID_FIELD"
    return None


def validate_config(cfg, session_state=None):
    if not isinstance(cfg, dict):
        return "INVALID_FIELD"
    required = ["night_start", "night_end", "hold_capacity_per_hour", "gap_timeout_ms", "accounts", "rules"]
    for k in required:
        if k not in cfg or cfg.get(k) is None:
            # rules could be None? no
            if k == "rules":
                if k not in cfg:
                    return "MISSING_FIELD"
                if cfg.get(k) is None:
                    return "MISSING_FIELD"
            else:
                if k not in cfg or cfg.get(k) is None:
                    return "MISSING_FIELD"
    # timestamps
    if parse_ts(cfg["night_start"]) is None:
        return "INVALID_FIELD"
    if parse_ts(cfg["night_end"]) is None:
        return "INVALID_FIELD"
    if not is_int(cfg["hold_capacity_per_hour"]) or cfg["hold_capacity_per_hour"] < 0:
        return "INVALID_FIELD"
    if not is_int(cfg["gap_timeout_ms"]) or cfg["gap_timeout_ms"] <= 0:
        return "INVALID_FIELD"
    accs = cfg["accounts"]
    if not isinstance(accs, list) or len(accs) == 0:
        return "INVALID_FIELD"
    for a in accs:
        if not isinstance(a, dict):
            return "INVALID_FIELD"
        for k in ["account_id", "customer_id", "balance"]:
            if k not in a or a.get(k) is None:
                return "MISSING_FIELD"
        if not is_str(a["account_id"]):
            return "INVALID_FIELD"
        if not is_str(a["customer_id"]):
            return "INVALID_FIELD"
        if not is_int(a["balance"]):
            return "INVALID_FIELD"
        if a["balance"] < 0:
            return "INVALID_FIELD"
    if not isinstance(cfg["rules"], dict):
        return "INVALID_FIELD"
    return None


def validate_event(raw, session_state):
    if not isinstance(raw, dict):
        return "MALFORMED_JSON"
    # envelope required
    for k in ["session_id", "seq", "type", "ts", "received_at"]:
        if k not in raw or raw.get(k) is None:
            return "MISSING_FIELD"
    if not is_str(raw["session_id"]):
        return "INVALID_FIELD"
    if not is_int(raw["seq"]):
        return "INVALID_FIELD"
    if raw["seq"] < 1:
        return "INVALID_FIELD"
    if not is_str(raw["type"]):
        return "INVALID_FIELD"
    if parse_ts(raw["ts"]) is None:
        return "INVALID_FIELD"
    if parse_ts(raw["received_at"]) is None:
        return "INVALID_FIELD"

    etype = raw["type"]
    if etype not in EVENT_TYPES:
        return "UNKNOWN_TYPE"

    # session existence (SESSION_START creates it)
    if etype != "SESSION_START" and session_state is None:
        return "UNKNOWN_SESSION"

    # type-specific
    if etype == "SESSION_START":
        if "config" not in raw or raw.get("config") is None:
            return "MISSING_FIELD"
        err = validate_config(raw["config"], session_state)
        if err:
            return err
    elif etype == "RULES_UPDATE":
        if "rules" not in raw or raw.get("rules") is None:
            return "MISSING_FIELD"
        if not isinstance(raw["rules"], dict):
            return "INVALID_FIELD"
    elif etype == "SESSION_END":
        pass
    elif etype in ("SIM_SWAP",):
        if "customer" not in raw or raw.get("customer") is None:
            return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
    elif etype in ("LOGIN",):
        for k in ["customer", "device_id", "geo", "success"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["device_id"]):
            return "INVALID_FIELD"
        if not is_str(raw["geo"]):
            return "INVALID_FIELD"
        if not isinstance(raw["success"], bool):
            return "INVALID_FIELD"
    elif etype == "DEVICE_CHANGE":
        for k in ["customer", "old_device_id", "new_device_id"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["old_device_id"]):
            return "INVALID_FIELD"
        if not is_str(raw["new_device_id"]):
            return "INVALID_FIELD"
    elif etype == "PASSWORD_RESET":
        for k in ["customer", "device_id", "method"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["device_id"]):
            return "INVALID_FIELD"
        if not is_str(raw["method"]):
            return "INVALID_FIELD"
    elif etype == "BENEFICIARY_ADD":
        for k in ["customer", "beneficiary"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        err = validate_beneficiary(raw["beneficiary"])
        if err:
            return err
    elif etype == "TRANSFER":
        for k in ["customer", "account_id", "amount", "rail", "device_id", "geo", "counterparty"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["account_id"]):
            return "INVALID_FIELD"
        if not is_int(raw["amount"]) or raw["amount"] <= 0:
            return "INVALID_FIELD"
        if raw["rail"] not in RAILS:
            return "INVALID_FIELD"
        if not is_str(raw["device_id"]):
            return "INVALID_FIELD"
        if not is_str(raw["geo"]):
            return "INVALID_FIELD"
        err = validate_counterparty(raw["counterparty"])
        if err:
            return err
        # memo optional
        if "memo" in raw and raw["memo"] is not None and not is_str(raw["memo"]):
            return "INVALID_FIELD"
        # account validity
        if raw["account_id"] not in session_state.account_ids():
            return "UNKNOWN_ACCOUNT"
        if raw["rail"] == "INTERNAL":
            if raw["counterparty"]["account_id"] not in session_state.account_ids():
                return "UNKNOWN_ACCOUNT"
    elif etype == "MFS_CASHOUT":
        for k in ["customer", "account_id", "amount", "agent_id", "geo"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["account_id"]):
            return "INVALID_FIELD"
        if not is_int(raw["amount"]) or raw["amount"] <= 0:
            return "INVALID_FIELD"
        if not is_str(raw["agent_id"]):
            return "INVALID_FIELD"
        if not is_str(raw["geo"]):
            return "INVALID_FIELD"
        if "memo" in raw and raw["memo"] is not None and not is_str(raw["memo"]):
            return "INVALID_FIELD"
        if raw["account_id"] not in session_state.account_ids():
            return "UNKNOWN_ACCOUNT"
    elif etype == "CARD_TXN":
        for k in ["customer", "account_id", "amount", "card_id", "merchant", "entry_mode"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["account_id"]):
            return "INVALID_FIELD"
        if not is_int(raw["amount"]) or raw["amount"] <= 0:
            return "INVALID_FIELD"
        if not is_str(raw["card_id"]):
            return "INVALID_FIELD"
        err = validate_merchant(raw["merchant"])
        if err:
            return err
        if raw["entry_mode"] not in ENTRY_MODES:
            return "INVALID_FIELD"
        if raw["account_id"] not in session_state.account_ids():
            return "UNKNOWN_ACCOUNT"
    elif etype == "BILL_PAY":
        for k in ["customer", "account_id", "amount", "biller_category"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["account_id"]):
            return "INVALID_FIELD"
        if not is_int(raw["amount"]) or raw["amount"] <= 0:
            return "INVALID_FIELD"
        if not is_str(raw["biller_category"]):
            return "INVALID_FIELD"
        if raw["account_id"] not in session_state.account_ids():
            return "UNKNOWN_ACCOUNT"
    elif etype == "SALARY_CREDIT":
        for k in ["customer", "account_id", "amount", "source"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["account_id"]):
            return "INVALID_FIELD"
        if not is_int(raw["amount"]) or raw["amount"] <= 0:
            return "INVALID_FIELD"
        if not is_str(raw["source"]):
            return "INVALID_FIELD"
        if raw["account_id"] not in session_state.account_ids():
            return "UNKNOWN_ACCOUNT"
    elif etype == "REMITTANCE_IN":
        for k in ["customer", "account_id", "amount", "source_country"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        err = validate_customer(raw["customer"])
        if err:
            return err
        if not is_str(raw["account_id"]):
            return "INVALID_FIELD"
        if not is_int(raw["amount"]) or raw["amount"] <= 0:
            return "INVALID_FIELD"
        if not is_str(raw["source_country"]):
            return "INVALID_FIELD"
        if raw["account_id"] not in session_state.account_ids():
            return "UNKNOWN_ACCOUNT"
    elif etype == "ANALYST_VERDICT":
        for k in ["ref_seq", "verdict"]:
            if k not in raw or raw.get(k) is None:
                return "MISSING_FIELD"
        if not is_int(raw["ref_seq"]):
            return "INVALID_FIELD"
        if raw["verdict"] not in VERDICTS:
            return "INVALID_FIELD"
    # memo optional already handled in specific types

    return None
