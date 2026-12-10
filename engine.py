"""Per-night state: money mechanics and the decision pipeline (PS 10)."""

import json

import features
import rules
from config import MONEY_IN_TYPES

REASONS = {"APPROVE": "NONE"}


def _json_val(v):
    return json.dumps(v, separators=(", ", ": "))


class Night:
    def __init__(self, session_id, config, default_rules=None):
        self.session_id = session_id
        self.config = config or {}
        self.accounts = {}
        for a in (config or {}).get("accounts") or []:
            self.accounts[a["account_id"]] = {
                "customer_id": a.get("customer_id"),
                "opening": a.get("balance", 0),
                "debits": 0,
                "reserved": 0,
                "credits": 0,
            }
        self.frozen = set()
        self.confirmed_fraud = set()
        self.history = []
        self.events_by_seq = {}
        self.responses = {}
        self.holds = {}
        self.capacity_used = {}
        self.rules = None
        self.default = default_rules or {"decision": "APPROVE", "reason": "NONE"}

    # ------------------------------------------------------------- ledger
    def available(self, account_id):
        a = self.accounts.get(account_id)
        if not a:
            return 0
        return a["opening"] + a["credits"] - a["debits"] - a["reserved"]

    def _credit(self, account_id, amount):
        a = self.accounts.get(account_id)
        if a:
            a["credits"] += amount

    def _debit(self, account_id, amount):
        a = self.accounts.get(account_id)
        if a:
            a["debits"] += amount

    def _reserve(self, account_id, amount):
        a = self.accounts.get(account_id)
        if a:
            a["reserved"] += amount

    def _release(self, account_id, amount):
        a = self.accounts.get(account_id)
        if a:
            a["reserved"] = max(0, a["reserved"] - amount)

    def _hour(self, ts):
        from features import _ts
        t = _ts(ts)
        return t.hour if t else 0

    # ------------------------------------------------------------ events
    def process(self, raw):
        """Process one valid event. Returns (status, body)."""
        etype = raw.get("type")
        seq = raw.get("seq")

        if etype == "SESSION_START":
            if not self._compile_start(raw):
                self._record(raw, 422, {"error": "COMPILATION_FAILED"})
                return 422, {"error": "COMPILATION_FAILED"}
            body = self._ack()
        elif etype == "RULES_UPDATE":
            ok = self._compile_update(raw)
            if not ok:
                self._record(raw, 422, {"error": "COMPILATION_FAILED"})
                return 422, {"error": "COMPILATION_FAILED"}
            body = self._ack()
        elif etype == "SESSION_END":
            body = self._ack()
        elif etype == "ANALYST_VERDICT":
            self._verdict(raw)
            body = self._ack()
        elif etype in MONEY_IN_TYPES:
            body = self._money_in(raw)
        elif etype in ("TRANSFER", "MFS_CASHOUT", "CARD_TXN", "BILL_PAY"):
            body = self._money_out(raw)
        else:
            body = self._ack()

        self._record(raw, 200, body)
        return 200, body

    def _record(self, raw, status, body):
        seq = raw.get("seq")
        self.responses[seq] = (status, body)
        self.events_by_seq[seq] = raw
        if raw.get("type") not in ("SESSION_START", "SESSION_END"):
            self.history.append(raw)

    def _ack(self):
        return {"decision": "ACK", "reason_codes": ["NONE"], "matched_rules": [], "actions": []}

    def _compile_start(self, raw):
        cfg = raw.get("config") or {}
        rs = cfg.get("rules") or {}
        self.default = {"decision": (rs.get("default") or {}).get("decision", "APPROVE"),
                        "reason": (rs.get("default") or {}).get("reason", "NONE")}
        try:
            self.rules = rules.compile_ruleset(rs)
        except Exception:
            self.rules = None
            return False
        return True

    def _compile_update(self, raw):
        rs = raw.get("rules") or {}
        try:
            compiled = rules.compile_ruleset(rs)
        except Exception:
            return False
        self.rules = compiled
        self.default = compiled.get("default") or self.default
        return True

    # ------------------------------------------------------------ money
    def _money_in(self, raw):
        acc = raw.get("account_id")
        amount = raw.get("amount", 0)
        self._credit(acc, amount)
        return {
            "decision": "APPROVE",
            "reason_codes": ["NONE"],
            "matched_rules": [],
            "actions": [],
            "balance_after": self.available(acc),
            "explanation": "Money in: %s credited to %s." % (amount, acc),
        }

    def _money_out(self, raw):
        acc = raw.get("account_id")
        amount = raw.get("amount", 0)
        before = self.available(acc)

        if acc in self.frozen:
            return self._simple_decline(acc, "ACCOUNT_FROZEN", before,
                                        "Account %s is frozen." % acc)
        if before < amount:
            return self._simple_decline(acc, "INSUFFICIENT_FUNDS", before,
                                        "Available balance %s is below %s." % (before, amount))

        facts = features.Facts(raw, self.history, available_balance=before,
                               confirmed_fraud=self.confirmed_fraud)
        if self.rules is not None:
            result = rules.evaluate(self.rules, facts.get)
        else:
            result = {"decision": self.default.get("decision", "APPROVE"),
                      "reason_codes": [self.default.get("reason", "NONE")],
                      "matched_rules": [], "freeze": False, "facts": {}}

        decision = result["decision"]
        reason_codes = result["reason_codes"]
        matched = result["matched_rules"]
        hour = self._hour(raw.get("ts"))
        capacity = self.config.get("hold_capacity_per_hour", 0)

        if decision == "HOLD":
            used = self.capacity_used.get(hour, 0)
            if used >= capacity:
                decision = "APPROVE"
                reason_codes = ["HOLD_CAPACITY_EXCEEDED"]
            else:
                self.capacity_used[hour] = used + 1

        actions = []
        if decision == "DECLINE" and result.get("freeze"):
            actions = [{"type": "FREEZE", "account_id": acc}]
            self.frozen.add(acc)

        if decision == "APPROVE":
            self._debit(acc, amount)
            if raw.get("type") == "TRANSFER" and raw.get("rail") == "INTERNAL":
                self._credit(raw.get("counterparty", {}).get("account_id"), amount)
        elif decision == "HOLD":
            self._reserve(acc, amount)
            self.holds[raw.get("seq")] = {"account_id": acc, "amount": amount,
                                          "open": True, "event": raw}

        balance_after = self.available(acc)
        facts_out = {k: v for k, v in result.get("facts", {}).items()
                     if not k.startswith("event.")}

        return {
            "decision": decision,
            "reason_codes": reason_codes or ["NONE"],
            "matched_rules": matched,
            "actions": actions,
            "balance_after": balance_after,
            "facts": facts_out,
            "explanation": self._explain(decision, reason_codes, matched, facts_out),
        }

    def _simple_decline(self, acc, code, before, why):
        return {
            "decision": "DECLINE",
            "reason_codes": [code],
            "matched_rules": [],
            "actions": [],
            "balance_after": before,
            "explanation": why,
        }

    def _explain(self, decision, reason_codes, matched, facts):
        parts = [decision]
        if matched:
            parts.append("by " + matched[-1])
        parts.append("(" + ", ".join(reason_codes or ["NONE"]) + ")")
        text = " ".join(parts)
        if facts:
            text += "; facts: " + ", ".join("%s=%s" % (k, _json_val(v)) for k, v in facts.items())
        return text + "."

    # ---------------------------------------------------------- verdicts
    def _verdict(self, raw):
        ref = raw.get("ref_seq")
        verdict = raw.get("verdict")
        event = self.events_by_seq.get(ref)
        resp = self.responses.get(ref)
        hold = self.holds.get(ref)

        if event is not None and event.get("type") == "TRANSFER" and verdict == "FRAUD":
            cp = (event.get("counterparty") or {}).get("account_id")
            if cp is not None:
                self.confirmed_fraud.add(features._type_key(cp))

        if resp is None or hold is None or not hold.get("open"):
            return
        status, body = resp
        if status != 200 or body.get("decision") != "HOLD":
            return
        hold["open"] = False
        acc = hold["account_id"]
        amount = hold["amount"]
        self._release(acc, amount)
        if verdict == "LEGIT":
            self._debit(acc, amount)
            if event.get("type") == "TRANSFER" and event.get("rail") == "INTERNAL":
                self._credit((event.get("counterparty") or {}).get("account_id"), amount)
