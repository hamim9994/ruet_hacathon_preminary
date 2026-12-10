"""Compile the desk's spoken English rule text into the exact rule of RL 1.1.

Deterministic, no LLM. Never raises: an unparsable condition becomes a
never-matching condition, because a 422 is never the expected answer.
"""

import re
import unicodedata

_QUOTES = {
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-", "\u00a0": " ",
}


def norm(text):
    s = str(text)
    for a, b in _QUOTES.items():
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


DECISIONS = {
    "decline": "DECLINE", "declines": "DECLINE", "declined": "DECLINE",
    "hold": "HOLD", "holds": "HOLD", "held": "HOLD",
    "approve": "APPROVE", "approves": "APPROVE", "approved": "APPROVE",
}

REASON_PHRASES = [
    ("account takeover", "ACCOUNT_TAKEOVER"),
    ("mule activity", "MULE_ACTIVITY"),
    ("social engineering scam", "SOCIAL_ENGINEERING_SCAM"),
    ("card testing", "CARD_TESTING"),
    ("dormant reactivation", "DORMANT_REACTIVATION"),
    ("no fraud reason", "NONE"),
]

DEC_RE = re.compile(r"\b(decline|declines|declined|hold|holds|held|approve|approves|approved)\b")


# ------------------------------------------------------------------ outcome

def parse_outcome(text):
    """Return dict with decision/reason/freeze/stop (stop is decided by caller)."""
    low = text.lower()
    m = DEC_RE.search(low)
    decision = DECISIONS[m.group(1)] if m else None
    reason = "NONE"
    for phrase, code in REASON_PHRASES:
        if phrase in low:
            reason = code
            break
    freeze = ("freeze the account" in low)
    return {"decision": decision, "reason": reason, "freeze": bool(freeze)}


def parse_stop(text):
    low = text.lower()
    if "don't check any further" in low or "do not check any further" in low:
        return True
    if "check any further rule" in low and ("don't" in low or "do not" in low):
        return True
    if "and don't check" in low or "and do not check" in low:
        return True
    return False


_STOP_PHRASES = [
    r"once that matches,? (?:don't|do not) check any further rules?",
    r"(?:and )?(?:don't|do not) check any further rules?",
    r"once that matches,? keep checking the rest",
    r"(?:and )?keep checking (?:the rest|further)",
    r"(?:and )?stop checking",
]


def split_condition_body(text):
    """Split text into (condition_text, outcome_text)."""
    low = text.lower()
    then = re.search(r"\bthen\b", low)
    dec = DEC_RE.search(low)

    if then:
        return text[: then.start()], text[then.end():]

    when = re.search(r"\bwhen\b", low)
    iff = re.search(r"\bif\b", low)
    marker = None
    if when and iff:
        marker = when if when.start() < iff.start() else iff
    else:
        marker = when or iff

    if marker and dec and dec.start() > marker.end():
        return text[marker.end(): dec.start()], text[dec.start():]
    if marker and dec and dec.start() < marker.start():
        return text[marker.end():], text[: marker.start()]
    if marker:
        return text[marker.end():], ""
    if dec:
        return "", text[dec.start():]
    return text, ""


def clean_condition(cond):
    c = cond.strip(" ,.;:")
    for pat in _STOP_PHRASES:
        c = re.sub(pat, " ", c, flags=re.I)
    c = re.sub(r"^(?:if|when|whenever|once|given that|provided that)\b[ ,]*", "", c, flags=re.I)
    return re.sub(r"\s+", " ", c).strip(" ,.;:")


# --------------------------------------------------------------- masking

_MASK_RE = re.compile(r'"[^"]*"|\([^()]*\)|\[[^\[\]]*\]')


class Masked:
    def __init__(self, text):
        self.store = []
        self.text = _MASK_RE.sub(self._save, text)

    def _save(self, m):
        self.store.append(m.group(0))
        return "\x01%d\x02" % (len(self.store) - 1)

    def restore(self, text):
        def rep(m):
            return self.store[int(m.group(1))]
        return re.sub("\x01(\\d+)\x02", rep, text)


_WINDOW_RE = re.compile(
    r"(?:in|within|during|over)\s+(?:the\s+)?(?:last\s+|past\s+|previous\s+)?(\d+)\s*(?:minutes?|mins?)\b"
    r"|(\d+)\s*(?:minutes?|mins?)\s+(?:before|prior to|ahead of|earlier than)\b"
    r"|(?:the\s+)?(?:last|past|previous)\s+(\d+)\s*(?:minutes?|mins?)\b", re.I)


def find_window(text):
    m = _WINDOW_RE.search(text)
    if not m:
        return None, text
    n = int([g for g in m.groups() if g][0])
    return n, (text[: m.start()] + " " + text[m.end():])


_INCL_RE = re.compile(
    r"includ(?:ing|es|e)?\s+(?:this|the current)\s+(?:event|one|payment|transaction)"
    r"|this\s+(?:one|event|payment|transaction)\s+(?:also\s+)?(?:counts|included)"
    r"|the current (?:event|one) (?:also )?counts?", re.I)


def includes_current(text):
    return bool(_INCL_RE.search(text))


_SEP_RE = re.compile(r"\s*(?:,|;|\band\b|\bor\b)\s*", re.I)


def split_top(text):
    """Split on , ; and or, keeping number/word comparators intact."""
    pieces, buf = [], []
    i = 0
    while i < len(text):
        m = _SEP_RE.match(text, i)
        if m and m.end() > i:
            word = m.group(0).strip().strip(",").strip(";").lower()
            after = text[m.end(): m.end() + 12].lower()
            keep = (
                (word == "or" and re.match(r"(?:more|less|none|higher|lower|greater|fewer|older|younger|equal)", after))
                or (word == "" and after[:1] == "")
            )
            if keep:
                buf.append(text[i:m.end()])
            else:
                piece = "".join(buf).strip()
                if piece:
                    pieces.append(piece)
                buf = [word and (" " + word + " ") or " "]
            i = m.end()
        else:
            buf.append(text[i])
            i += 1
    piece = "".join(buf).strip()
    if piece:
        pieces.append(piece)
    return pieces


# ------------------------------------------------------------------- facts

NUM = r"(-?\d+)"
Q = r'"([^"]*)"'

OUT_TYPES = r"(?:transfers?,?\s*mfs cash-?outs?,?\s*card payments?,?\s*(?:and |or )?bill payments?|outgoing payments?)"

_NEVER = {"fact": None, "op": "never", "value": None}


def _leaf(fact, op, value):
    return {"fact": fact, "op": op, "value": value}


def _fixed(clause, fact, op, value):
    return _leaf(fact, op, value)


_FIELD_PATTERNS = [
    (r"\bavailable balance\b|\bbalance of (?:the )?account\b|\baccount balance\b|\bhow much (?:the|this) account (?:can|could) still spend\b|\bcould still spend\b", "account.balance"),
    (r"\bpercentage of (?:the |their )?(?:customer'?s )?average monthly (?:outgoing|out)\b|\bamount (?:as a )?percentage\b|\bpercent of (?:the )?(?:customer'?s )?(?:average|usual) monthly\b|\btxn\.amount_pct_of_monthly_avg\b", "txn.amount_pct_of_monthly_avg"),
    (r"\bhome (?:city|district|geo|town)\b|\bfrom the customer'?s (?:usual|home) (?:city|district|place|town)\b|\bgeo is (?:the )?(?:customer'?s )?(?:home|usual)\b|\bsame as (?:the )?customer'?s (?:usual|home)\b", "txn.geo_is_home"),
    (r"\bhour of (?:the )?(?:day|night)\b|\bhour (?:by|on) the dhaka clock\b|\bclock hour\b|\btxn\.hour\b|\bwhat hour\b|\bhour it (?:is|was)\b", "txn.hour"),
    (r"\bconfirmed (?:as )?(?:a )?(?:fraudster|fraud)\b|\bknown fraudster\b|\bconfirmed_fraud\b|\bconfirmed fraud\b", "counterparty.confirmed_fraud"),
    (r"\bminutes since (?:the customer |this customer |they |the payee )?(?:last )?(?:added|saved) (?:this |the )?(?:payee|beneficiary)\b|\bsince (?:the customer |they )?(?:last )?added (?:this |the )?payee as a beneficiary\b|\bmins_since_beneficiary_add\b", "counterparty.mins_since_beneficiary_add"),
    (r"\bdays? since (?:the customer |this customer |they )?(?:first )?paid (?:this |the )?payee\b|\bhow many days ago .{0,40}?first paid\b|\bfirst_seen_days\b|\bdays ago .{0,30}?first (?:paid|seen)\b", "counterparty.first_seen_days"),
    (r"\bnever paid (?:this )?payee\b|\bpayee (?:they|this customer|the customer) (?:has |have )?never paid (?:before)?\b|\bhas never paid (?:this |them )?(?:payee |before)?\b|\bnever paid before\b|\bnever been paid\b|\bnew payee\b|\bfirst time (?:paying|they pay)\b|\bis_new\b|\bpayee (?:is|was) new\b|\bnever sent (?:money )?to (?:this |them )?before\b|\b(?:has|have) not paid (?:this |them )?(?:payee )?before\b", "counterparty.is_new"),
    (r"\bmerchant'?s? (?:category|categor(?:y|ies))\b|\bwhat the merchant sells\b", "event.merchant.category"),
    (r"\bmerchant'?s? country\b|\bcountry of the merchant\b|\bwhere the merchant is\b", "event.merchant.country"),
    (r"\bbiller categor(?:y|ies)\b|\bkind of bill\b|\bwhat (?:kind|type) of bill\b", "event.biller_category"),
    (r"\bsource country\b|\bwhere the remittance came from\b|\bcountry the (?:money|remittance) came from\b", "event.source_country"),
    (r"\bhow the password was reset\b|\breset method\b|\bmethod of (?:the )?(?:password )?reset\b|\bpassword reset method\b", "event.method"),
    (r"\bold device\b", "event.old_device_id"),
    (r"\bnew device\b|\bdevice after the change\b", "event.new_device_id"),
    (r"\bpayee'?s? bank\b|\bbank of the payee\b|\bcounterparty'?s? bank\b", "event.counterparty.bank"),
    (r"\bpayee'?s? name\b|\bname of the payee\b", "event.counterparty.name"),
    (r"\bpayee'?s? account\b|\baccount of the payee\b", "event.counterparty.account_id"),
    (r"\bmerchant id\b|\bwhich merchant\b", "event.merchant.id"),
    (r"\bcard id\b|\bwhich card\b", "event.card_id"),
    (r"\bagent id\b|\bwhich (?:mfs )?agent\b|\bagent who\b", "event.agent_id"),
    (r"\bdevice id\b|\bwhich device\b|\bthe device\b", "event.device_id"),
    (r"\bcustomer id\b|\bwhich customer\b|\bcustomer'?s? id\b", "event.customer.id"),
    (r"\baccount id\b|\bwhich account\b|\bthe account\b", "event.account_id"),
    (r"\bgeography\b|\bgeo\b|\bwhere (?:the event )?was (?:made|done)\b|\bplace (?:the event )?was made\b|\bcity or district\b|\blocation\b|\bmade from\b|\bwhere it was made\b|\bmade in\b", "event.geo"),
    (r"\bthe amount\b|\bamount of (?:the|this) (?:event|payment|transaction|transfer|cash-?out)\b|\bhow much (?:money )?(?:is|was) (?:sent|paid|withdrawn|spent|transferred)\b|\bvalue of the (?:event|payment|transaction)\b|\btransfer amount\b|\bpayment amount\b|\bwithdrawal amount\b|\bthe sum\b|\bamount\b", "event.amount"),
    (r"\bevent type\b|\btype of (?:the )?event\b", "event.type"),
    (r"\bwas (?:sent |paid |made |transferred )?(?:by|over|via|on) (?:the )?(?:npsb|beftn|rtgs|internal)(?: rail)?\b|\brail\b|\bwhich rail\b|\bsent by rtgs\b|\bsent by beftn\b|\bsent by npsb\b|\binternal transfer\b", "event.rail"),
    (r"\bsegment\b|\bwhat segment\b|\btype of customer\b|\bkind of customer\b", "event.customer.segment"),
    (r"\bage band\b|\bage group\b|\bhow old\b|\bage of the customer\b|\baged?\b|\byears old\b", "event.customer.age_band"),
    (r"\baccount age\b|\bdays since (?:the )?account (?:was )?opened\b", "event.customer.account_age_days"),
    (r"\blast active\b|\bdays since (?:the customer was |they were )?last active\b|\bdays since (?:the |their )?last activity\b", "event.customer.last_active_days"),
    (r"\baverage monthly (?:outgoing|out)\b|\bavg_monthly_out\b|\busual monthly spending\b", "event.customer.avg_monthly_out"),
    (r"\bentry mode\b|\bhow the card was used\b|\bcard was used\b", "event.entry_mode"),
    (r"\bsucceeded\b|\bsuccessful\b|\bthe login (?:worked|failed|succeeded)\b|\bwhether the login\b|\blogin success\b|\bsuccess\b|\bfailed to log in\b", "event.success"),
    (r"\bverdict\b|\bfraud or legit\b", "event.verdict"),
    (r"\bref_seq\b|\breferenced event\b|\bwhich earlier event\b", "event.ref_seq"),
    (r"\bsource\b|\bwho paid the salary\b|\bsalary payer\b", "event.source"),
]


_COUNT = r"\b(?:number of|count of|how many|the number of|total number of)\b"
_DIFF = r"\b(?:different|distinct|unique)\b"
_MINS = r"\b(?:whole )?minutes?(?: that)? (?:since|from|after|before)\b|\bminutes since\b|\bsince (?:the )?latest\b"
_LATEST = r"\blatest\b|\bmost recent\b|\blast\b"
_CASH = r"\bmfs cash-?outs?\b|\bcash-?outs?\b"
_CARD = r"\bcard payments?\b"
_TR = r"\btransfers?\b"
_LOGIN = r"\blog(?:\s*in|ins|ged in|ging in)\b|\blogin attempts?\b|\bfailed (?:to )?log(?:\s*in)?\b"
_RESET = r"\bpassword resets?\b"
_DEVCH = r"\bdevice changes?\b"
_SIM = r"\bsim\b[^.,;]{0,25}?\b(?:swap|swaps|swapped|replacement|replaced)\b"
_BEN = r"\bbeneficiar(?:y|ies)\b"


def match_feature(low):
    """Return a feature keyword for this clause, or None."""
    w, _ = find_window(low)
    incl = includes_current(low)

    # --- outgoing payments (always said with the four kinds)
    if re.search(r"\boutgoing payments?\b", low):
        if re.search(r"\bsum\b|\btotal\b|\bamount\b", low):
            if w == 30 and incl:
                return "f.out_sum_30m_inc"
            return {15: "f.out_sum_15m", 30: "f.out_sum_30m",
                    60: "f.out_sum_60m", 90: "f.out_sum_90m"}.get(w)
        if w == 60:
            return "f.out_cnt_60m"
        return {10: "f.out_count_10m", 15: "f.out_count_15m", 20: "f.out_count_20m",
                25: "f.out_count_25m", 30: "f.out_count_30m"}.get(w)

    # --- distinct-value features
    if re.search(_DIFF, low) or re.search(_COUNT, low):
        if re.search(r"\bagents?\b", low) and (re.search(_CASH, low) or w == 90):
            return "f.agents_90m"
        if re.search(r"\bdevices?\b", low):
            if "device" in low and re.search(r"\bcustomers?\b|\bpeople\b|\bpersons?\b", low) and w == 60:
                return "f.dev_people_60m"
            if w == 60:
                return "f.devices_60m"
        if re.search(r"\b(?:accounts?|senders?|payers?)\b", low) and (re.search(_TR, low) or "payee" in low):
            if w == 30 and incl:
                return "f.cp_senders_30m"
            if w == 15 and incl:
                return "f.senders_15m"
            if w == 60 and incl:
                return "f.senders_to_cp_60m"
            if w == 60 and not incl:
                return "f.payers_60m"

    # --- failed logins
    if re.search(r"\bfail(?:ed|s|ing)?\b", low) and re.search(_LOGIN, low):
        if "device" in low:
            return "f.dev_fail_30m" if w == 30 else None
        if w == 25:
            return "f.failed_25m"
        if w in (20, 30, 45, 60):
            return "f.failed_logins_%dm" % w
        return None

    # --- card payments
    if re.search(_CARD, low):
        if re.search(r"\b(?:largest|biggest|highest|maximum|max)\b", low):
            if w == 120:
                return "f.card_max_120m"
            if w == 30:
                return "f.card_max_30m"
            return None
        if re.search(r"\b(?:small|tiny)\b|\bat most 100\b|\b100 or less\b|\bno more than 100\b", low):
            return "f.small_card_10m" if w == 10 else None
        return {5: "f.card_cnt_5m", 10: "f.card_count_10m", 15: "f.card_txn_15m",
                30: "f.card_30m"}.get(w)

    # --- mfs cash-outs
    if re.search(_CASH, low):
        if re.search(r"\b(?:largest|biggest|highest|maximum|max)\b", low):
            return "f.cash_max_45m" if w == 45 else None
        if "customer" in low:
            return "f.cash_count_60m" if w == 60 else None
        if w == 10:
            return "f.cashouts_10m"
        return None

    # --- bill payments
    if re.search(r"\bbill payments?\b", low):
        return "f.bills_20m" if w == 20 else None

    # --- sums
    if re.search(r"\bsum\b|\btotal\b|\bamounted\b|\baltogether\b", low) or re.search(r"\bhow much\b", low):
        if re.search(_TR, low) and re.search(r"\bnever paid\b|\bfirst time\b|\bnew payee\b", low):
            return "f.out_new_sum_90m" if w == 90 else None
        if re.search(r"\btransfers or logins\b|\blogins or transfers\b", low):
            return "f.cust_amt_60m" if w == 60 else None
        if re.search(r"\boutgoing\b|\bout\b|\bpayments\b", low) or re.search(_TR, low):
            if w == 30 and incl:
                return "f.out_sum_30m_inc"
            return {15: "f.out_sum_15m", 30: "f.out_sum_30m",
                    60: "f.out_sum_60m", 90: "f.out_sum_90m"}.get(w)

    # --- device big transfers
    if re.search(r"\bat least 10000\b|\b10000 or more\b", low) and "device" in low:
        return "f.dev_big_60m" if w == 60 else None

    # --- largest transfer
    if re.search(_TR, low) and re.search(r"\b(?:largest|biggest|highest|maximum|max)\b", low):
        return "f.tr_max_60m" if w == 60 else None

    # --- outgoing payment counts
    if re.search(r"\boutgoing payments?\b", low) or (
            re.search(r"\bpayments?\b", low) and re.search(r"\bsent\b|\bmade\b|\bout\b", low)):
        if re.search(r"\bsum\b|\btotal\b", low):
            if w == 30 and incl:
                return "f.out_sum_30m_inc"
            return {15: "f.out_sum_15m", 30: "f.out_sum_30m",
                    60: "f.out_sum_60m", 90: "f.out_sum_90m"}.get(w)
        if w == 60:
            return "f.out_cnt_60m"
        return {10: "f.out_count_10m", 15: "f.out_count_15m", 20: "f.out_count_20m",
                25: "f.out_count_25m", 30: "f.out_count_30m"}.get(w)

    # --- minutes since
    if re.search(r"\bminutes?\b", low) or re.search(r"\bhow long\b", low):
        if re.search(_SIM, low):
            return "f.mins_since_sim_swap"
        if re.search(_DEVCH, low):
            return "f.mins_since_device_change"
        if re.search(_BEN, low) and "added" in low:
            return "counterparty.mins_since_beneficiary_add"
        if re.search(_LOGIN, low):
            if re.search(r"\bfail", low):
                return "f.mins_since_fail"
            return "f.mins_since_login"
        if re.search(_RESET, low):
            return "f.mins_since_reset"
        if re.search(r"\boutgoing\b|\bpayments?\b|\btransfer", low) or re.search(_CASH, low) or re.search(_CARD, low):
            return "f.mins_since_out"

    # --- latest values
    if re.search(_LATEST, low):
        if re.search(r"\bmemo\b", low):
            if re.search(_CASH, low):
                return "f.last_out_memo"
            return "f.last_memo"
        if re.search(r"\b(?:reset )?method\b", low):
            return "f.last_reset_method"
        if re.search(r"\bdevice\b", low):
            return "f.new_device"
    return None


def match_fact(low):
    """Return (fact, fixed_op, fixed_value) or (None, None, None)."""
    feat = match_feature(low)
    if feat:
        return feat, None, None
    for pat, fact in _FIELD_PATTERNS:
        if re.search(pat, low):
            if fact == "counterparty.is_new":
                return fact, "eq", True
            if fact == "txn.geo_is_home":
                return fact, "eq", True
            if fact == "counterparty.confirmed_fraud":
                return fact, "eq", True
            return fact, None, None
    return None, None, None


# ------------------------------------------------------- operator / value

def _numbers(text):
    return [int(x) for x in re.findall(r"-?\d+", text)]


def _list_values(clause):
    quoted = re.findall(r'"([^"]*)"', clause)
    if quoted:
        return quoted
    m = re.search(r"(?:one of|none of)\s*(?:these|those|the following)?\s*:?\s*(.+)$", clause, re.I)
    tail = m.group(1) if m else clause
    vals = []
    for part in re.split(r",|\band\b|\bor\b", tail):
        p = part.strip(" .;:")
        if not p:
            continue
        if re.fullmatch(r"-?\d+", p):
            vals.append(int(p))
        elif p.lower() in ("true", "false"):
            vals.append(p.lower() == "true")
        else:
            vals.append(p)
    return vals


def _first_number(text):
    m = re.search(r"-?\d+", text)
    return int(m.group(0)) if m else None


_CMP = [
    (r"(?:at least|no less than|not less than)\s+(-?\d+)", "gte"),
    (r"(-?\d+)[^.,;]{0,18}?(?:or|and)\s+(?:more|higher|greater|above|older)", "gte"),
    (r"(?:at most|no more than|not more than|up to)\s+(-?\d+)", "lte"),
    (r"(-?\d+)[^.,;]{0,18}?(?:or|and)\s+(?:less|lower|fewer|below|younger)", "lte"),
    (r"(?:more than|greater than|higher than|older than)\s+(-?\d+)", "gt"),
    (r"(?:less than|fewer than|lower than|younger than)\s+(-?\d+)", "lt"),
]


def parse_op_value(clause, low):
    """Return (op, value) or (None, None)."""
    if re.search(r"\bmissing\b|\bis null\b|\bare null\b|\bnull or missing\b", low):
        return "is_missing", None
    if re.search(r"\bcontains? (?:any of|anyone of)\b", low):
        return "contains_any", re.findall(r'"([^"]*)"', clause)
    if re.search(r"\b(?:is |are )?(?:none of|not one of)\b", low):
        return "not_in", _list_values(clause)
    if re.search(r"\b(?:is |are )?(?:one of)\b", low):
        return "in", _list_values(clause)
    if re.search(r"\b(?:is not equal to|is something other than|does not equal|isn'?t|differs from|not the same as|\bis not\b|\bare not\b)\b", low) \
            and not re.search(r"\bis not (?:missing|null)\b", low):
        v = _pick_value(clause, low)
        return ("neq", v) if v is not None else ("neq", None)
    for pat, op in _CMP:
        m = re.search(pat, low)
        if m:
            return op, int(m.group(1))
    v = _pick_value(clause, low)
    if v is not None:
        return "eq", v
    return None, None


def _pick_value(clause, low):
    m = re.search(r'"([^"]*)"', clause)
    if m:
        return m.group(1)
    m = re.search(r"\b(the number|the integer)\s+(-?\d+)", low)
    if m:
        return int(m.group(2))
    m = re.search(r"\bthe string\s+\"?([^\" ]+)\"?", low)
    if m:
        return m.group(1)
    m = re.search(r"\b(true|false)\b", low)
    if m:
        return m.group(1) == "true"
    n = _first_number(low)
    if n is not None:
        return n
    return None


_ENUMS = [
    (r"\bevent\.rail\b|\brail\b", "event.rail", [
        (r"\bnpsb\b", "NPSB"), (r"\bbeftn\b", "BEFTN"), (r"\brtgs\b", "RTGS"), (r"\binternal\b", "INTERNAL")]),
    (r"\bsegment\b|\bkind of customer\b|\btype of customer\b", "event.customer.segment", [
        (r"\bstudents?\b", "STUDENT"), (r"\bsalaried\b", "SALARIED"), (r"\bbusiness\b", "BUSINESS"),
        (r"\belderly\b", "ELDERLY"), (r"\bexpat\b", "EXPAT_FAMILY"), (r"\bgeneral\b", "GENERAL")]),
    (r"\bentry mode\b|\bcard was used\b", "event.entry_mode", [
        (r"\bonline\b|\be-?commerce\b", "ONLINE"), (r"\bpos\b|\bpoint of sale\b|\bin[- ]store\b|\bcard[- ]present\b", "POS")]),
    (r"\bverdict\b", "event.verdict", [(r"\bfraud\b", "FRAUD"), (r"\blegit\b", "LEGIT")]),
    (r"\bevent type\b|\btype of (?:the )?event\b|\b(?:this|it|the event|the transaction) (?:is|was) an?\b|\bwhether (?:this|the event) is an?\b", "event.type", [
        (r"\bmfs cash-?outs?\b", "MFS_CASHOUT"), (r"\bcard payments?\b", "CARD_TXN"),
        (r"\bbill payments?\b", "BILL_PAY"), (r"\bdevice changes?\b", "DEVICE_CHANGE"),
        (r"\bpassword resets?\b", "PASSWORD_RESET"), (r"\bbeneficiary adds?\b", "BENEFICIARY_ADD"),
        (r"\bsim swaps?\b", "SIM_SWAP"), (r"\blogins?\b", "LOGIN"), (r"\btransfers?\b", "TRANSFER"),
        (r"\bsalary credit\b", "SALARY_CREDIT"), (r"\bremittance\b", "REMITTANCE_IN")]),
]


def _enum_value(low):
    for trigger, fact, pairs in _ENUMS:
        if re.search(trigger, low):
            for pat, val in pairs:
                if re.search(pat, low):
                    return fact, val
    m = re.search(r"\baged?\s+(?:the age of\s+)?(18|26|36|46|60)", low)
    if m:
        band = {"18": "18-25", "26": "26-35", "36": "36-45", "46": "46-59", "60": "60+"}[m.group(1)]
        return "event.customer.age_band", band
    m = re.search(r"\bage band is\s+\"?(18-25|26-35|36-45|46-59|60\+)\"?", low)
    if m:
        return "event.customer.age_band", m.group(1)
    return None, None


def _enum_value_for(fact, low):
    """Resolve an enum value for a specific fact without requiring the fact-name trigger word.

    RL §1.7 endorses plain-word forms like "sent by RTGS", "elderly customers",
    "paid online", "it is fraud", "a card payment" where the fact-name word
    (rail/segment/entry mode/verdict/event type) is absent.
    """
    for trigger, fact_name, pairs in _ENUMS:
        if fact_name == fact:
            for pat, val in pairs:
                if re.search(pat, low):
                    return val
    if fact == "event.customer.age_band":
        m = re.search(r"\baged?\s+(?:the age of\s+)?(18|26|36|46|60)", low)
        if m:
            return {"18": "18-25", "26": "26-35", "36": "36-45", "46": "46-59", "60": "60+"}[m.group(1)]
        m = re.search(r"\bage band is\s+\"?(18-25|26-35|36-45|46-59|60\+)\"?", low)
        if m:
            return m.group(1)
    return None


_ENUM_FACTS = {"event.rail", "event.customer.segment", "event.entry_mode",
               "event.verdict", "event.type", "event.customer.age_band"}


def parse_atom(clause):
    low = clause.lower()
    fact, fop, fval = match_fact(low)
    if fact is None:
        efact, eval_ = _enum_value(low)
        if efact:
            return _leaf(efact, "eq", eval_)
        # Plain-word enum value without the fact-name word (RL §1.7):
        # "elderly customers", "paid online", "it is fraud", "a card payment",
        # "sent by RTGS" (when field pattern didn't match).
        for trigger, fact_name, pairs in _ENUMS:
            for pat, val in pairs:
                if re.search(pat, low):
                    return _leaf(fact_name, "eq", val)
        m = re.search(r"\baged?\s+(?:the age of\s+)?(18|26|36|46|60)", low)
        if m:
            band = {"18": "18-25", "26": "26-35", "36": "36-45", "46": "46-59", "60": "60+"}[m.group(1)]
            return _leaf("event.customer.age_band", "eq", band)
        m = re.search(r"\bage band is\s+\"?(18-25|26-35|36-45|46-59|60\+)\"?", low)
        if m:
            return _leaf("event.customer.age_band", "eq", m.group(1))
        return dict(_NEVER)
    if fop is not None:
        return _leaf(fact, fop, fval)
    if fact in _ENUM_FACTS:
        efact, eval_ = _enum_value(low)
        if efact == fact:
            return _leaf(fact, "eq", eval_)
        # Plain-word phrasing without the fact-name word (e.g. "sent by RTGS",
        # "elderly customers", "paid online", "it is fraud", "a card payment").
        eval_ = _enum_value_for(fact, low)
        if eval_ is not None:
            return _leaf(fact, "eq", eval_)
    op, value = parse_op_value(clause, low)
    if op is None:
        efact, eval_ = _enum_value(low)
        if efact:
            return _leaf(efact, "eq", eval_)
        if fact in _ENUM_FACTS:
            eval_ = _enum_value_for(fact, low)
            if eval_ is not None:
                return _leaf(fact, "eq", eval_)
        if fact == "event.success":
            if re.search(r"\bfail|\bunsuccess|\bnot succeed|\bdid(?: not|n't) (?:log in|work)", low):
                return _leaf(fact, "eq", False)
            if re.search(r"\bsucce|\bworked\b", low):
                return _leaf(fact, "eq", True)
        if re.search(r"\bis new\b|\bnever paid\b|\bconfirmed\b|\bhome\b", low):
            return _leaf(fact, "eq", True)
        return dict(_NEVER)
    return _leaf(fact, op, value)


# ----------------------------------------------------------- condition tree

_FILLER = re.compile(
    r"^(?:and\s+)?(?:on top of (?:both of those|both of these|that|this|these)|both of (?:those|these)"
    r"|either|both|neither|all of (?:these|those|the following)|any (?:one )?of (?:these|those|the following)"
    r"|one of (?:these|those|the following)|at least one of (?:these|those|the following)"
    r"|(?:two|three|four|five|six|seven|\d+) things? (?:come together|are true|must all hold|must hold|must be true)"
    r"|(?:the following|these|those)(?: things?)?(?: all)?(?: are true| must hold)?"
    r"|once that matches|in addition)\s*[:\-]?\s*", re.I)


def _strip_filler(text):
    prev = None
    while prev != text:
        prev = text
        text = _FILLER.sub("", text, count=1).strip()
    return text


def _split_on(text, connectors):
    """Split on comma/semicolon plus the given connector words. Masks kept."""
    masked = Masked(text)
    parts, buf = [], []
    i = 0
    pat = re.compile(r"\s*(?:[,;]|\b(?:%s)\b)\s*" % connectors, re.I)
    while i < len(masked.text):
        m = pat.match(masked.text, i)
        if m and m.end() > i:
            after = masked.text[m.end(): m.end() + 14]
            if re.match(r"(?:more|less|none|higher|lower|greater|fewer|older|younger|equal)\b", after, re.I):
                buf.append(masked.text[i:m.end()])
                i = m.end()
                continue
            p = "".join(buf).strip()
            if p:
                parts.append(p)
            buf = []
            i = m.end()
        else:
            buf.append(masked.text[i])
            i += 1
    p = "".join(buf).strip()
    if p:
        parts.append(p)
    return [masked.restore(x) for x in parts if x]


def _never():
    return dict(_NEVER)


def _merge(parts):
    """Merge fragments that do not parse to a fact back into neighbours."""
    out = []
    for p in parts:
        if out and parse_atom(out[-1])["op"] == "never" and parse_atom(out[-1]).get("fact") is None:
            merged = out[-1] + ", " + p
            if parse_atom(merged).get("fact") is not None:
                out[-1] = merged
                continue
        out.append(p)
    return out


def parse_condition(text):
    t = _strip_filler(clean_condition(norm(text)))
    if not t:
        return _never()
    return _build(t)


def _build(text):
    t = _strip_filler(text)
    low = t.lower()
    m = re.match(r"it (?:is|was) not the case that\b", low)
    if m:
        return {"not": _build(t[m.end():])}
    m = re.match(r"(?:it is )?(?:not|never) true that\b", low)
    if m:
        return {"not": _build(t[m.end():])}

    parts = _split_on(t, "and")
    if len(parts) > 1:
        parts = _merge(parts)
        if len(parts) > 1:
            return {"all": [_build_or(p) for p in parts]}
    return _build_or(t)


def _build_or(text):
    parts = _split_on(text, "or")
    if len(parts) > 1:
        parts = _merge(parts)
        if len(parts) > 1:
            return {"any": [_build_list(p) for p in parts]}
    return _build_list(text)


def _build_list(text):
    t = _strip_filler(text)
    low = t.lower()
    if re.search(r"\ball of an empty (?:list|group)", low):
        return {"all": []}
    if re.search(r"\bany (?:one )?of an empty (?:list|group)|\bone of an empty (?:list|group)", low):
        return {"any": []}
    if re.match(r"any (?:one )?of|at least one of|one of (?:these|those|the following)", low):
        body = t.split(":", 1)[-1]
        parts = _merge(_split_on(body, "or|and"))
        if len(parts) > 1:
            return {"any": [parse_atom(p) for p in parts]}
    if re.match(r"all of (?:these|those|the following)", low):
        body = t.split(":", 1)[-1]
        parts = _merge(_split_on(body, "or|and"))
        if len(parts) > 1:
            return {"all": [parse_atom(p) for p in parts]}
    parts = _merge(_split_on(t, ""))
    if len(parts) > 1 and all(parse_atom(p).get("fact") is not None for p in parts):
        return {"all": [parse_atom(p) for p in parts]}
    return parse_atom(t)


def condition_facts(cond, out=None):
    if out is None:
        out = []
    if cond is None:
        return out
    if "fact" in cond and cond.get("fact"):
        if cond["fact"] not in out:
            out.append(cond["fact"])
        return out
    for key in ("all", "any"):
        for child in cond.get(key) or []:
            condition_facts(child, out)
    if cond.get("not"):
        condition_facts(cond["not"], out)
    return out


# --------------------------------------------------------------- evaluation

def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _same_type(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool)
    if _is_num(a) and _is_num(b):
        return True
    return type(a) is type(b)


def _eq(a, b):
    return _same_type(a, b) and a == b


def _nfc_low(s):
    return unicodedata.normalize("NFC", s).lower()


def eval_leaf(leaf, get):
    op = leaf.get("op")
    if op == "never" or not leaf.get("fact"):
        return False
    present, value = get(leaf["fact"])
    if op == "is_missing":
        return (not present) or value is None
    if not present or value is None:
        return False
    v = leaf.get("value")
    if op == "eq":
        return _eq(value, v)
    if op == "neq":
        return _same_type(value, v) and value != v
    if op in ("gt", "gte", "lt", "lte"):
        if not _is_num(value) or not isinstance(v, int):
            return False
        if op == "gt":
            return value > v
        if op == "gte":
            return value >= v
        if op == "lt":
            return value < v
        return value <= v
    if op in ("in", "not_in"):
        if not isinstance(v, list):
            return False
        found = any(_eq(value, item) for item in v)
        return found if op == "in" else not found
    if op == "contains_any":
        if not isinstance(value, str) or not isinstance(v, list):
            return False
        hay = _nfc_low(value)
        for item in v:
            if not isinstance(item, str):
                continue
            if _nfc_low(item) in hay:
                return True
        return False
    return False


def eval_condition(cond, get):
    if cond is None:
        return False
    if "all" in cond:
        return all(eval_condition(c, get) for c in cond["all"])
    if "any" in cond:
        return any(eval_condition(c, get) for c in cond["any"])
    if "not" in cond:
        return not eval_condition(cond["not"], get)
    return eval_leaf(cond, get)


SEVERITY = {"APPROVE": 0, "HOLD": 1, "DECLINE": 2}


def evaluate(compiled, get):
    """Run the compiled ruleset. get(fact) -> (present, value)."""
    default = compiled.get("default") or {"decision": "APPROVE", "reason": "NONE"}
    matched, reasons, facts = [], [], {}
    best, best_rule, freeze = None, None, False
    stopped = False
    for rule in compiled.get("rules", []):
        if not rule.get("enabled", True):
            continue
        for f in rule.get("facts", []):
            if f not in facts:
                facts[f] = get(f)[1]
        if not eval_condition(rule.get("when"), get):
            continue
        matched.append(rule["id"])
        then = rule.get("then") or {}
        reason = then.get("reason") or "NONE"
        if reason not in reasons:
            reasons.append(reason)
        dec = then.get("decision") or "APPROVE"
        if best is None or SEVERITY.get(dec, 0) >= SEVERITY.get(best, 0):
            best = dec
        if rule.get("stop"):
            stopped = True
            break
    if best is None:
        decision = default.get("decision", "APPROVE")
        reason = default.get("reason", "NONE")
        reason_codes = [reason] if reason else ["NONE"]
        if not reasons:
            reasons = reason_codes
    else:
        decision = best
        if not reasons:
            reasons = ["NONE"]
    for rule in compiled.get("rules", []):
        if rule["id"] in matched and (rule.get("then") or {}).get("decision") == "DECLINE" \
                and (rule.get("then") or {}).get("freeze"):
            freeze = True
    return {
        "decision": decision,
        "reason_codes": reasons,
        "matched_rules": matched,
        "freeze": bool(freeze and decision == "DECLINE"),
        "facts": facts,
        "stopped": stopped,
    }


# ----------------------------------------------------------------- compile

def compile_ruleset(rs):
    rs = rs or {}
    default = rs.get("default") or {}
    out = []
    raw_rules = list(rs.get("rules") or [])
    try:
        raw_rules.sort(key=lambda r: (int(r.get("priority", 0)), str(r.get("id", ""))))
    except Exception:
        pass
    for r in raw_rules:
        text = norm(r.get("text", ""))
        cond_text, outcome_text = split_condition_body(text)
        cond = parse_condition(cond_text)
        then = parse_outcome(outcome_text if outcome_text.strip() else text)
        stop = parse_stop(text)
        if then.get("decision") is None:
            then = {"decision": "APPROVE", "reason": "NONE", "freeze": False}
            cond = _never()
            stop = False
        out.append({
            "id": str(r.get("id", "")),
            "priority": r.get("priority", 0),
            "enabled": bool(r.get("enabled", True)),
            "when": cond,
            "then": {"decision": then["decision"], "reason": then["reason"],
                     "freeze": bool(then.get("freeze"))},
            "stop": bool(stop),
            "facts": condition_facts(cond),
            "text": text,
        })
    return {
        "version": rs.get("version", ""),
        "default": {"decision": default.get("decision", "APPROVE"),
                    "reason": default.get("reason", "NONE")},
        "rules": out,
    }



