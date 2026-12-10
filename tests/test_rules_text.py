"""Breadth test of the desk-English -> rule compiler (`rules.compile_ruleset`).

Every rule text below is written the way rl_raw.txt §1.7 ("How the desk speaks")
says the desk speaks it, and its condition uses only keywords of the §2 keyword
table. Comments cite the §1.7 convention and/or the §2 keyword row each phrasing
comes from, so a failure can be judged against the spec rather than against this
file.

Run: python -m pytest tests/test_rules_text.py -q
"""

import json
import os
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import rules

DEFAULT = {"decision": "APPROVE", "reason": "NONE"}


# ------------------------------------------------------------------ helpers

def _ruleset(*texts):
    return {
        "version": "T-1",
        "default": dict(DEFAULT),
        "rules": [
            {"id": "R%d" % (i + 1), "priority": 10 * (i + 1),
             "enabled": True, "text": t}
            for i, t in enumerate(texts)
        ],
    }


def compile_one(text):
    return rules.compile_ruleset(_ruleset(text))["rules"][0]


def make_get(facts):
    def get(fact):
        return (fact in facts, facts.get(fact))
    return get


def d(obj):
    return json.dumps(obj, sort_keys=True)


# ------------------------------------------------- compiled-shape CASES
# (case id, rule text, expected when, expected then, expected stop,
#  spec reference for the phrasing)
CASES = [
    (  # §1.7 Boundaries: gte "X or more"; §2 event.amount; §1.7 outcome words
        "amount-gte-or-more",
        "If the amount is 50000 Taka or more, then decline it as mule activity, and keep checking the rest.",
        {"fact": "event.amount", "op": "gte", "value": 50000},
        {"decision": "DECLINE", "reason": "MULE_ACTIVITY", "freeze": False},
        False,
        "§1.7 Boundaries 'X or more'; §2 event.amount; §2 MULE_ACTIVITY/'continue'.",
    ),
    (  # §1.7 Boundaries: gte "at least X"; stop true word
        "amount-gte-at-least-stop",
        "Decline it as card testing when the amount is at least 100, and don't check any further rules.",
        {"fact": "event.amount", "op": "gte", "value": 100},
        {"decision": "DECLINE", "reason": "CARD_TESTING", "freeze": False},
        True,
        "§1.7 Boundaries 'at least X'; §1.7 outcome 'don't check any further rules'; §2 CARD_TESTING.",
    ),
    (  # §1.7 Boundaries: lte "X or less"; §1.7 outcome 'hold it (for the analysts)'
        "amount-lte-or-less",
        "If the amount is 100 or less, hold it (for the analysts) as card testing, and keep checking the rest.",
        {"fact": "event.amount", "op": "lte", "value": 100},
        {"decision": "HOLD", "reason": "CARD_TESTING", "freeze": False},
        False,
        "§1.7 Boundaries 'X or less' + outcome 'hold it (for the analysts)'; §2 CARD_TESTING.",
    ),
    (  # §1.7 Boundaries: gt "more than X"
        "amount-gt-more-than",
        "If the amount is more than 5000 Taka, approve it with no fraud reason, and keep checking the rest.",
        {"fact": "event.amount", "op": "gt", "value": 5000},
        {"decision": "APPROVE", "reason": "NONE", "freeze": False},
        False,
        "§1.7 Boundaries 'more than X'; §1.7/§2 NONE = 'with no fraud reason'.",
    ),
    (  # §1.7 Boundaries: lt "less than X"
        "amount-lt-less-than",
        "If the amount is less than 10 Taka, approve it with no fraud reason, and keep checking the rest.",
        {"fact": "event.amount", "op": "lt", "value": 10},
        {"decision": "APPROVE", "reason": "NONE", "freeze": False},
        False,
        "§1.7 Boundaries 'less than X'; §1.7/§2 NONE.",
    ),
    (  # §1.7 Names (the doc's own worked example for f.out_count_10m)
        "outgoing-count-10m",
        "If the number of outgoing payments (transfers, MFS cash-outs, card payments or bill payments) "
        "from the same account in the 10 minutes before this one is 3 or more, decline it as card testing, "
        "and keep checking the rest.",
        {"fact": "f.out_count_10m", "op": "gte", "value": 3},
        {"decision": "DECLINE", "reason": "CARD_TESTING", "freeze": False},
        False,
        "§1.7 Names example: that exact phrase is f.out_count_10m; §2 f.out_count_{10}m row.",
    ),
    (  # §1.7 worked example verbatim (Night 0 P-03, R-2 rule R-ATO-02);
        # the doc prints the expected compiled rule for this text.
        "doc-example-ato-02",
        "Decline it as an account takeover and freeze the account when three things come together: "
        "the customer's latest SIM swap was 60 minutes ago or less, it's a transfer to a payee this "
        "customer has never paid before, and either the amount is at least 50000 Taka or this account "
        "already made at least 1 outgoing payment (a transfer, MFS cash-out, card payment or bill payment) "
        "in the 10 minutes before this one. Once that matches, don't check any further rules.",
        {"all": [
            {"fact": "f.mins_since_sim_swap", "op": "lte", "value": 60},
            {"fact": "counterparty.is_new", "op": "eq", "value": True},
            {"any": [
                {"fact": "event.amount", "op": "gte", "value": 50000},
                {"fact": "f.out_count_10m", "op": "gte", "value": 1},
            ]},
        ]},
        {"decision": "DECLINE", "reason": "ACCOUNT_TAKEOVER", "freeze": True},
        True,
        "rl_raw.txt §1.7 worked example (R-2/R-ATO-02) with its printed compiled JSON.",
    ),
    (  # §1.7 worked example verbatim (R-2/R-ATO-03), printed compiled JSON.
        "doc-example-ato-03",
        "If the customer has failed to log in 2 or more times in the 45 minutes before this event, "
        "and their SIM was swapped 60 minutes ago or less, hold it for the analysts as an account "
        "takeover, and keep checking the rest.",
        {"all": [
            {"fact": "f.failed_logins_45m", "op": "gte", "value": 2},
            {"fact": "f.mins_since_sim_swap", "op": "lte", "value": 60},
        ]},
        {"decision": "HOLD", "reason": "ACCOUNT_TAKEOVER", "freeze": False},
        False,
        "rl_raw.txt §1.7 worked example (R-2/R-ATO-03) with its printed compiled JSON.",
    ),
    (  # §1.7 Types: booleans true/false; §2 event.success row ('whether the login worked')
        "login-failed-boolean",
        "If the login failed, decline it as an account takeover and freeze the account, "
        "and don't check any further rules.",
        {"fact": "event.success", "op": "eq", "value": False},
        {"decision": "DECLINE", "reason": "ACCOUNT_TAKEOVER", "freeze": True},
        True,
        "§1.7 Types booleans + §2 event.success ('whether the login worked'); freeze/stop words.",
    ),
    (  # §1.7 published enum values in plain words: 'elderly customers'
        "segment-elderly",
        "If the customer is elderly, hold it for the analysts as social engineering scam, "
        "and keep checking the rest.",
        {"fact": "event.customer.segment", "op": "eq", "value": "ELDERLY"},
        {"decision": "HOLD", "reason": "SOCIAL_ENGINEERING_SCAM", "freeze": False},
        False,
        "§1.7 Published enum values 'elderly customers'; §2 event.customer.segment / SOCIAL_ENGINEERING_SCAM.",
    ),
    (  # §1.7 published enum values: 'aged 60 or more' for "60+"
        "age-band-60-plus",
        "If the customer is aged 60 or more, hold it for the analysts as social engineering scam, "
        "and keep checking the rest.",
        {"fact": "event.customer.age_band", "op": "eq", "value": "60+"},
        {"decision": "HOLD", "reason": "SOCIAL_ENGINEERING_SCAM", "freeze": False},
        False,
        "§1.7 Published enum values literally gives 'aged 60 or more' for \"60+\"; §2 event.customer.age_band.",
    ),
    (  # §1.7 published enum values: entry modes in plain words
        "entry-mode-online",
        "If the card payment was made online, decline it as card testing, and keep checking the rest.",
        {"fact": "event.entry_mode", "op": "eq", "value": "ONLINE"},
        {"decision": "DECLINE", "reason": "CARD_TESTING", "freeze": False},
        False,
        "§1.7 Published enum values (entry modes in plain words); §2 event.entry_mode ONLINE/POS.",
    ),
    (  # §1.7 published enum values: 'sent by RTGS'
        "rail-rtgs",
        "If the transfer was sent by RTGS, hold it for the analysts as social engineering scam, "
        "and keep checking the rest.",
        {"fact": "event.rail", "op": "eq", "value": "RTGS"},
        {"decision": "HOLD", "reason": "SOCIAL_ENGINEERING_SCAM", "freeze": False},
        False,
        "§1.7 Published enum values example 'sent by RTGS'; §2 event.rail row.",
    ),
    (  # §1.7 Not and missing: not = 'it is not the case that ...', said once
        "not-home-geo",
        "If it is not the case that the transfer's geo is the customer's home city, hold it for the "
        "analysts as account takeover, and keep checking the rest.",
        {"not": {"fact": "txn.geo_is_home", "op": "eq", "value": True}},
        {"decision": "HOLD", "reason": "ACCOUNT_TAKEOVER", "freeze": False},
        False,
        "§1.7 Not and missing 'it is not the case that ...'; §2 txn.geo_is_home row.",
    ),
    (  # §2 counterparty.confirmed_fraud row
        "confirmed-fraudster",
        "If the payee has been confirmed as a fraudster, decline it as mule activity and freeze the "
        "account, and don't check any further rules.",
        {"fact": "counterparty.confirmed_fraud", "op": "eq", "value": True},
        {"decision": "DECLINE", "reason": "MULE_ACTIVITY", "freeze": True},
        True,
        "§2 counterparty.confirmed_fraud row ('confirmed this payee as a fraudster'); freeze/stop words.",
    ),
    (  # §1.7 Numbers + §1.7 gt 'more than X'; §2 event.customer.last_active_days
        "last-active-days-gt",
        "If the days since the customer was last active is more than 180, hold it for the analysts "
        "as dormant reactivation, and keep checking the rest.",
        {"fact": "event.customer.last_active_days", "op": "gt", "value": 180},
        {"decision": "HOLD", "reason": "DORMANT_REACTIVATION", "freeze": False},
        False,
        "§2 event.customer.last_active_days ('Days since the customer was last active'); §1.7 gt 'more than'.",
    ),
    (  # §1.7 Grouping: 'either ... or ...'
        "either-or",
        "If either the login failed or the amount is at least 50000 Taka, hold it for the analysts "
        "as account takeover, and keep checking the rest.",
        {"any": [
            {"fact": "event.success", "op": "eq", "value": False},
            {"fact": "event.amount", "op": "gte", "value": 50000},
        ]},
        {"decision": "HOLD", "reason": "ACCOUNT_TAKEOVER", "freeze": False},
        False,
        "§1.7 Grouping 'either ... or ...'; §2 event.success / event.amount rows.",
    ),
    (  # §1.7 Grouping: 'both ... and ...'
        "both-and",
        "If both the amount is at least 50000 Taka and the login failed, decline it as an account "
        "takeover and freeze the account, and don't check any further rules.",
        {"all": [
            {"fact": "event.amount", "op": "gte", "value": 50000},
            {"fact": "event.success", "op": "eq", "value": False},
        ]},
        {"decision": "DECLINE", "reason": "ACCOUNT_TAKEOVER", "freeze": True},
        True,
        "§1.7 Grouping 'both ... and ...'; §2 event.amount / event.success.",
    ),
    (  # §1.7 open text values in double quotes; §2 event.merchant.country row
        "merchant-country-neq",
        'If the merchant\'s country is not equal to "BD", hold it for the analysts as mule activity, '
        "and keep checking the rest.",
        {"fact": "event.merchant.country", "op": "neq", "value": "BD"},
        {"decision": "HOLD", "reason": "MULE_ACTIVITY", "freeze": False},
        False,
        "§1.7 Open text values in double quotes + neq 'is not equal to'; §2 event.merchant.country.",
    ),
    (  # §1.7 Freeze is said independently of stop: freeze + 'keep checking the rest'
        "decline-freeze-keep-checking",
        "If the amount is at least 50000 Taka, decline it as mule activity and freeze the account, "
        "and keep checking the rest.",
        {"fact": "event.amount", "op": "gte", "value": 50000},
        {"decision": "DECLINE", "reason": "MULE_ACTIVITY", "freeze": True},
        False,
        "§1.7 Freeze true: 'and freeze the account' (allowed on a DECLINE rule); 'continue' word.",
    ),
    (  # §1.7 published entry mode value, POS
        "entry-mode-pos",
        "If the card payment was made at a point of sale, decline it as card testing, and keep checking the rest.",
        {"fact": "event.entry_mode", "op": "eq", "value": "POS"},
        {"decision": "DECLINE", "reason": "CARD_TESTING", "freeze": False},
        False,
        "§1.7 Published enum values (entry modes in plain words); §2 event.entry_mode POS.",
    ),
    (  # §1.7 boolean via plain 'never paid before' wording; §2 counterparty.is_new
        "is-new-never-paid",
        "If the payee has never been paid before, decline it as mule activity and freeze the account, "
        "and don't check any further rules.",
        {"fact": "counterparty.is_new", "op": "eq", "value": True},
        {"decision": "DECLINE", "reason": "MULE_ACTIVITY", "freeze": True},
        True,
        "§2 counterparty.is_new ('first_seen is null' = never paid before); §1.7 Types booleans.",
    ),
]


@pytest.mark.parametrize(
    "rid,text,when,then,stop,ref", CASES, ids=[c[0] for c in CASES])
def test_text_compiles_to_expected_rule(rid, text, when, then, stop, ref):
    compiled = compile_one(text)
    assert compiled["when"] == when, (
        "%s\nrule text: %s\nspec ref: %s\nexpected when: %s\nactual when:   %s"
        % (rid, text, ref, d(when), d(compiled["when"])))
    assert compiled["then"] == then, (
        "%s\nrule text: %s\nspec ref: %s\nexpected then: %s\nactual then:   %s"
        % (rid, text, ref, d(then), d(compiled["then"])))
    assert compiled["stop"] is stop, (
        "%s\nrule text: %s\nexpected stop: %s\nactual stop:   %s"
        % (rid, text, stop, compiled["stop"]))


# ------------------------------------------------- compiled-shape DEFECTS
# These are phrasings that follow the rl_raw.txt §1.7 conventions literally.
# They are asserted with the spec-correct expected shape; a failure here is a
# compiler gap, documented in the report with expected/actual JSON.

def test_DEFECT_enum_is_one_of():
    """§1.7 Lists: 'is one of' on a published-enum fact must be `in`, not eq.""" 
    text = 'If the segment is one of these: STUDENT, ELDERLY, hold it for the analysts as mule activity, and keep checking the rest.'
    expected = {"fact": "event.customer.segment", "op": "in", "value": ["STUDENT", "ELDERLY"]}
    actual = compile_one(text)["when"]
    assert actual == expected, (
        "rule text: %s\n§1.7 Lists 'is one of' + §2 event.customer.segment\n"
        "expected: %s\nactual:   %s" % (text, d(expected), d(actual)))


def test_DEFECT_enum_is_none_of():
    """§1.7 Lists: 'is none of' on a rail must be `not_in`.""" 
    text = "If the transfer's rail is none of these: NPSB, BEFTN, hold it for the analysts as mule activity, and keep checking the rest."
    expected = {"fact": "event.rail", "op": "not_in", "value": ["NPSB", "BEFTN"]}
    actual = compile_one(text)["when"]
    assert actual == expected, (
        "rule text: %s\n§1.7 Lists 'is none of' + §2 event.rail\n"
        "expected: %s\nactual:   %s" % (text, d(expected), d(actual)))


def test_DEFECT_enum_neq_polarity():
    """§1.7 Not and missing: neq 'is not equal to' on a segment must stay neq.""" 
    text = "If the customer's segment is not equal to ELDERLY, approve it with no fraud reason, and keep checking the rest."
    expected = {"fact": "event.customer.segment", "op": "neq", "value": "ELDERLY"}
    actual = compile_one(text)["when"]
    assert actual == expected, (
        "rule text: %s\n§1.7 neq 'is not equal to' + §2 event.customer.segment\n"
        "expected: %s\nactual:   %s" % (text, d(expected), d(actual)))


def test_DEFECT_contains_any_convention():
    """§1.7 Lists: 'contains any of these, ignoring case: ...' must compile to contains_any."""
    text = ('If the merchant\'s category contains any of these, ignoring case: "GAMBLING", "CRYPTO", '
            "decline it as mule activity, and keep checking the rest.")
    expected = {"fact": "event.merchant.category", "op": "contains_any",
                "value": ["GAMBLING", "CRYPTO"]}
    actual = compile_one(text)["when"]
    assert actual == expected, (
        "rule text: %s\n§1.7 Lists contains_any convention + §2 event.merchant.category\n"
        "expected: %s\nactual:   %s" % (text, d(expected), d(actual)))


def test_DEFECT_memo_is_missing():
    """§1.7 is_missing 'is missing or null' on §2 event.memo must compile to is_missing."""
    text = ("If the memo is missing or null, hold it for the analysts as social engineering scam, "
            "and keep checking the rest.")
    expected = {"fact": "event.memo", "op": "is_missing", "value": None}
    actual = compile_one(text)["when"]
    assert actual == expected, (
        "rule text: %s\n§2 event.memo row + §1.7 'is missing or null'\n"
        "expected: %s\nactual:   %s" % (text, d(expected), d(actual)))


# ------------------------------------------------------- evaluation checks

def _eval(text_or_texts, facts, rules_meta=None):
    if isinstance(text_or_texts, str):
        text_or_texts = [text_or_texts]
    rs = _ruleset(*text_or_texts)
    if rules_meta:
        for r, meta in zip(rs["rules"], rules_meta):
            r.update(meta)
    compiled = rules.compile_ruleset(rs)
    return rules.evaluate(compiled, make_get(facts))


def test_eval_amount_boundary():
    """amount gte 50000 matches at the boundary, not below it."""
    text = "If the amount is 50000 Taka or more, then decline it as mule activity, and keep checking the rest."
    hit = _eval(text, {"event.amount": 50000})
    assert hit["decision"] == "DECLINE"
    assert hit["reason_codes"] == ["MULE_ACTIVITY"]
    assert hit["matched_rules"] == ["R1"]
    assert hit["stopped"] is False
    miss = _eval(text, {"event.amount": 49999})
    assert miss["decision"] == "APPROVE"
    assert miss["reason_codes"] == ["NONE"]
    assert miss["matched_rules"] == []


def test_eval_feature_count():
    """f.out_count_10m gte 3 matches with 3 and misses with 2."""
    text = ("If the number of outgoing payments (transfers, MFS cash-outs, card payments or bill payments) "
            "from the same account in the 10 minutes before this one is 3 or more, decline it as card "
            "testing, and keep checking the rest.")
    hit = _eval(text, {"f.out_count_10m": 3})
    assert hit["matched_rules"] == ["R1"]
    assert hit["decision"] == "DECLINE"
    assert hit["reason_codes"] == ["CARD_TESTING"]
    miss = _eval(text, {"f.out_count_10m": 2})
    assert miss["matched_rules"] == []
    assert miss["decision"] == "APPROVE"


def test_eval_boolean_stop_and_freeze():
    """event.success false -> DECLINE + freeze + stopped; true -> default APPROVE."""
    text = ("If the login failed, decline it as an account takeover and freeze the account, "
            "and don't check any further rules.")
    hit = _eval(text, {"event.success": False})
    assert hit["decision"] == "DECLINE"
    assert hit["reason_codes"] == ["ACCOUNT_TAKEOVER"]
    assert hit["freeze"] is True
    assert hit["stopped"] is True
    miss = _eval(text, {"event.success": True})
    assert miss["decision"] == "APPROVE"
    assert miss["reason_codes"] == ["NONE"]
    assert miss["freeze"] is False


def test_eval_doc_example_all_any():
    """The §1.7 worked example R-ATO-02: all3 / any2 semantics on hand-built facts."""
    text = ("Decline it as an account takeover and freeze the account when three things come together: "
            "the customer's latest SIM swap was 60 minutes ago or less, it's a transfer to a payee this "
            "customer has never paid before, and either the amount is at least 50000 Taka or this account "
            "already made at least 1 outgoing payment (a transfer, MFS cash-out, card payment or bill payment) "
            "in the 10 minutes before this one. Once that matches, don't check any further rules.")
    hit = _eval(text, {"f.mins_since_sim_swap": 45, "counterparty.is_new": True,
                       "event.amount": 60000})
    assert hit["matched_rules"] == ["R1"]
    assert hit["decision"] == "DECLINE"
    assert hit["reason_codes"] == ["ACCOUNT_TAKEOVER"]
    assert hit["freeze"] is True
    assert hit["stopped"] is True
    # is_new false -> the all fails even though the any is satisfied
    miss = _eval(text, {"f.mins_since_sim_swap": 45, "counterparty.is_new": False,
                        "event.amount": 60000, "f.out_count_10m": 0})
    assert miss["matched_rules"] == []
    assert miss["decision"] == "APPROVE"
    # the any branch satisfied by the feature instead of the amount
    hit2 = _eval(text, {"f.mins_since_sim_swap": 10, "counterparty.is_new": True,
                        "event.amount": 100, "f.out_count_10m": 2})
    assert hit2["matched_rules"] == ["R1"]
    assert hit2["decision"] == "DECLINE"


def test_eval_stop_prevents_later_matching_rule():
    """A matched stop rule ends evaluation; the later rule is not in matched_rules."""
    stop_text = ("If the amount is at least 50000 Taka, decline it as mule activity and freeze the "
                 "account, and don't check any further rules.")
    later_text = ("If the amount is at least 1 Taka, hold it for the analysts as card testing, "
                  "and keep checking the rest.")
    res = _eval([stop_text, later_text], {"event.amount": 60000})
    assert res["matched_rules"] == ["R1"]
    assert res["stopped"] is True
    assert res["decision"] == "DECLINE"
    assert res["reason_codes"] == ["MULE_ACTIVITY"]
    # without the matching stop rule the later rule would be checked too
    res2 = _eval(["If the amount is less than 10 Taka, decline it as mule activity, and keep checking the rest.",
                  later_text], {"event.amount": 60000})
    assert res2["matched_rules"] == ["R2"]
    assert res2["decision"] == "HOLD"
    assert res2["stopped"] is False
