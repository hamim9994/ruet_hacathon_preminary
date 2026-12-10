import json
import os

os.environ.setdefault("DATABASE_URL", "")

from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def load_night0():
    with open("test.json") as f:
        data = json.load(f)
    return data


def test_night0_replay():
    data = load_night0()
    # send seq deliveries in wave order: seq wave first then ooo wave order
    # Build delivery order per waves: first all seq-wave in seq order, then ooo wave in given order
    deliveries = {d["event"]["seq"]: d for d in data["deliveries"]}
    # Determine order: seq wave deliveries sorted by seq, then ooo wave order
    order = []
    # seq wave deliveries except those in ooo wave, in seq order, but keep seq1,2 before ooo
    # Follow delivery order, replacing ooo block with wave order
    seq_wave_seqs = [d["event"]["seq"] for d in data["deliveries"] if d.get("wave") == "seq"]
    ooo_order = data["waves"][0]["order"] if data.get("waves") else []
    # Build: first seq-wave seqs with seq <=2, then ooo, then rest seq-wave
    for s in sorted(seq_wave_seqs):
        if s <= 2:
            order.append(s)
    for s in ooo_order:
        order.append(s)
    for s in sorted(seq_wave_seqs):
        if s > 2 and s not in order:
            order.append(s)
    for d in data["deliveries"]:
        if d["event"]["seq"] not in order:
            order.append(d["event"]["seq"])

    # send seq=1 alone first
    # Actually order already has seq1 first
    # send seq 1,2 synchronously
    for seq in [1, 2]:
        d = deliveries[seq]
        r = client.post("/decide", json=d["event"])
        assert r.status_code == d["status"], f"seq {seq}: {r.status_code} {r.text}"
    # ooo wave concurrent
    from concurrent.futures import ThreadPoolExecutor
    ooo_seqs = data["waves"][0]["order"]
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {seq: ex.submit(client.post, "/decide", json=deliveries[seq]["event"]) for seq in ooo_seqs}
        for seq in ooo_seqs:
            r = futs[seq].result()
            d = deliveries[seq]
            assert r.status_code == d["status"], f"seq {seq}: {r.status_code} {r.text}"
    # rest
    for seq in [5, 6, 7]:
        d = deliveries[seq]
        r = client.post("/decide", json=d["event"])
        assert r.status_code == d["status"], f"seq {seq}: {r.status_code} {r.text}"
        if d["status"] == 200 and seq != 6:
            body = r.json()
            exp = d["body"]
            for k in ["decision", "reason_codes", "matched_rules", "actions"]:
                if k in exp:
                    assert body.get(k) == exp[k], f"seq {seq} {k}: {body.get(k)} != {exp[k]}"
            if "balance_after" in exp:
                assert body.get("balance_after") == exp["balance_after"], f"seq {seq} balance"
            if "facts" in exp:
                assert body.get("facts") == exp["facts"], f"seq {seq} facts"


def test_duplicate_replay():
    # replay seq 6 duplicate
    data = load_night0()
    ev = [d["event"] for d in data["deliveries"] if d["event"]["seq"] == 6][0]
    r1 = client.post("/decide", json=ev)
    # second duplicate
    r2 = client.post("/decide", json=ev)
    assert r1.status_code == r2.status_code
    assert r1.json() == r2.json()


def test_payload_mismatch():
    data = load_night0()
    ev = [d["event"] for d in data["deliveries"] if d["event"]["seq"] == 6][0]
    bad = json.loads(json.dumps(ev))
    bad["amount"] = 99999
    r = client.post("/decide", json=bad)
    # seq already processed -> PAYLOAD_MISMATCH
    assert r.status_code == 409
    assert r.json() == {"error": "PAYLOAD_MISMATCH"}


def test_validation_missing_field():
    r = client.post("/decide", json={"session_id": "X", "seq": 1, "type": "LOGIN", "ts": "2026-12-10T22:30:00+06:00", "received_at": "2026-12-10T22:30:00+06:00"})
    # missing customer etc -> MISSING_FIELD or UNKNOWN_SESSION
    assert r.status_code in (400,)
    assert "error" in r.json()


def test_malformed_json():
    r = client.post("/decide", data="{not json", headers={"content-type": "application/json"})
    assert r.status_code == 400
    assert r.json() == {"error": "MALFORMED_JSON"}


def test_unknown_session():
    r = client.post("/decide", json={
        "session_id": "NOPE", "seq": 2, "type": "LOGIN", "ts": "2026-12-10T22:30:00+06:00",
        "received_at": "2026-12-10T22:30:00+06:00", "customer": {
            "id": "C", "segment": "SALARIED", "age_band": "26-35", "account_age_days": 1,
            "last_active_days": 1, "avg_monthly_out": 1, "home_geo": "Dhaka"
        }, "device_id": "D", "geo": "Dhaka", "success": True
    })
    assert r.status_code == 400
    assert r.json() == {"error": "UNKNOWN_SESSION"}
