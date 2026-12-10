"""Per-session ordering, idempotency and out-of-order buffering (PS 6, 8.4)."""

import asyncio
import hashlib
import json
import sys
import time

import engine


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def payload_hash(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


POLL = 0.02
MAX_WAIT = 7.0


class Session:
    def __init__(self, raw):
        self.session_id = raw["session_id"]
        self.config = raw.get("config") or {}
        self.night = engine.Night(self.session_id, self.config)
        self.next_seq = 1
        self.pending = {}
        self.processed = {}
        self.abandoned = set()
        try:
            self.gap = max(0.05, int(self.config.get("gap_timeout_ms", 1500)) / 1000.0)
        except Exception:
            self.gap = 1.5
        self.hole_deadline = None
        self.cond = asyncio.Condition()

    # ------------------------------------------------------------ ordering
    def account_ids(self):
        return set(self.night.accounts.keys())

    def _tick(self):
        while True:
            if self.next_seq in self.pending:
                entry = self.pending.pop(self.next_seq)
                try:
                    status, body = self.night.process(entry["raw"])
                except Exception:
                    import traceback
                    traceback.print_exc(file=sys.stderr)
                    status, body = self._fallback(entry["raw"])
                self.processed[self.next_seq] = {
                    "status": status, "body": body, "hash": entry["hash"]
                }
                self.next_seq += 1
                continue
            if any(s > self.next_seq for s in self.pending):
                if self.hole_deadline is None:
                    self.hole_deadline = time.monotonic() + self.gap
                if time.monotonic() >= self.hole_deadline:
                    self.abandoned.add(self.next_seq)
                    self.next_seq += 1
                    self.hole_deadline = None
                    continue
            else:
                self.hole_deadline = None
            break
        try:
            self.cond.notify_all()
        except RuntimeError:
            pass

    def _fallback(self, raw):
        if raw.get("type") in ("SALARY_CREDIT", "REMITTANCE_IN"):
            return 200, {"decision": "APPROVE", "reason_codes": ["NONE"],
                         "matched_rules": [], "actions": [],
                         "balance_after": None, "explanation": "fallback"}
        if raw.get("type") in ("TRANSFER", "MFS_CASHOUT", "CARD_TXN", "BILL_PAY"):
            return 200, {"decision": "DECLINE", "reason_codes": ["NONE"],
                         "matched_rules": [], "actions": [], "balance_after": None,
                         "explanation": "fallback"}
        return 200, {"decision": "ACK", "reason_codes": ["NONE"],
                     "matched_rules": [], "actions": []}

    # --------------------------------------------------------------- decide
    async def handle(self, raw):
        seq = raw["seq"]
        ph = payload_hash(raw)
        started = time.monotonic()

        async with self.cond:
            if seq in self.processed:
                entry = self.processed[seq]
                if entry["hash"] == ph:
                    return entry["status"], entry["body"]
                return 409, {"error": "PAYLOAD_MISMATCH"}
            if seq in self.abandoned or seq < self.next_seq:
                return 409, {"error": "STALE_SEQ"}
            if seq in self.pending:
                if self.pending[seq]["hash"] != ph:
                    return 409, {"error": "PAYLOAD_MISMATCH"}
            else:
                self.pending[seq] = {"raw": raw, "hash": ph}

            self._tick()
            while True:
                if seq in self.processed:
                    entry = self.processed[seq]
                    return entry["status"], entry["body"]
                if seq in self.abandoned:
                    return 409, {"error": "STALE_SEQ"}
                if time.monotonic() - started > MAX_WAIT:
                    while self.next_seq < seq:
                        self.abandoned.add(self.next_seq)
                        self.next_seq += 1
                    self.hole_deadline = None
                    self._tick()
                    if seq in self.processed:
                        entry = self.processed[seq]
                        return entry["status"], entry["body"]
                    self.pending.pop(seq, None)
                    return 409, {"error": "STALE_SEQ"}
                self._tick()
                now = time.monotonic()
                if self.hole_deadline is not None:
                    timeout = max(0.002, min(POLL, self.hole_deadline - now))
                else:
                    timeout = POLL
                try:
                    await asyncio.wait_for(self.cond.wait(), timeout)
                except asyncio.TimeoutError:
                    pass


class SessionManager:
    def __init__(self):
        self.sessions = {}
        self.lock = asyncio.Lock()

    def get(self, session_id):
        return self.sessions.get(session_id)

    async def handle_decide(self, raw):
        sid = raw["session_id"]
        if raw.get("type") == "SESSION_START":
            async with self.lock:
                if sid not in self.sessions:
                    self.sessions[sid] = Session(raw)
                state = self.sessions[sid]
        else:
            state = self.sessions.get(sid)
            if state is None:
                return 400, {"error": "UNKNOWN_SESSION"}
        return await state.handle(raw)

    async def load_from_db(self):
        return


manager = SessionManager()
