"""
Night Watch API Test Script

Reads test.json (Night 0 fixture), sends each delivery to the running server,
and compares the actual response against the expected status and body.
Reports how many passed and how many failed.

Usage:
    python test.py

Prerequisites:
    The API server must be running at http://127.0.0.1:8000
    (start with: uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1)
"""

import json
import sys
import httpx

BASE_URL = "http://127.0.0.1:8000"
FIXTURE_PATH = "test.json"


def normalize_body(body):
    """
    Normalize a response body for comparison.
    - Sort lists that should be order-independent (like actions)
    - Keep dict key order as-is (JSON comparison is order-independent)
    """
    if body is None:
        return None
    if isinstance(body, dict):
        return {k: normalize_body(v) for k, v in body.items()}
    if isinstance(body, list):
        return [normalize_body(v) for v in body]
    return body


def compare_response(actual_status, actual_body, expected_status, expected_body):
    """
    Compare actual response against expected.
    Returns (passed, error_message).
    """
    if actual_status != expected_status:
        return False, "status mismatch: got %d, expected %d" % (actual_status, expected_status)

    # Normalize both for comparison
    actual = normalize_body(actual_body)
    expected = normalize_body(expected_body)

    if actual != expected:
        # Find first differing key for a better error message
        if isinstance(actual, dict) and isinstance(expected, dict):
            all_keys = set(actual.keys()) | set(expected.keys())
            for k in sorted(all_keys):
                if actual.get(k) != expected.get(k):
                    return False, "body mismatch at key '%s': got %r, expected %r" % (
                        k, actual.get(k), expected.get(k)
                    )
        return False, "body mismatch: got %r, expected %r" % (actual, expected)

    return True, None


def main():
    # Load fixture
    try:
        with open(FIXTURE_PATH, "r", encoding="utf-8") as f:
            fixture = json.load(f)
    except FileNotFoundError:
        print("ERROR: %s not found" % FIXTURE_PATH)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print("ERROR: invalid JSON in %s: %s" % (FIXTURE_PATH, e))
        sys.exit(1)

    deliveries = fixture.get("deliveries", [])
    print("Night: %s" % fixture.get("night", "unknown"))
    print("Total deliveries: %d" % len(deliveries))
    print("=" * 60)

    client = httpx.Client(base_url=BASE_URL, timeout=10.0)

    passed = 0
    failed = 0
    failures = []

    for i, delivery in enumerate(deliveries):
        event = delivery["event"]
        expected_status = delivery["status"]
        expected_body = delivery["body"]
        seq = event.get("seq", "?")
        etype = event.get("type", "?")
        wave = delivery.get("wave", "seq")

        try:
            resp = client.post("/decide", json=event)
            actual_status = resp.status_code
            try:
                actual_body = resp.json()
            except Exception:
                actual_body = resp.text

            ok, err = compare_response(actual_status, actual_body, expected_status, expected_body)
        except Exception as e:
            ok = False
            err = "request exception: %s" % e
            actual_status = "N/A"
            actual_body = "N/A"

        if ok:
            passed += 1
            print("  PASS  seq=%-3s type=%-18s wave=%-6s status=%d" % (seq, etype, wave, actual_status))
        else:
            failed += 1
            failures.append({
                "seq": seq,
                "type": etype,
                "wave": wave,
                "error": err,
                "actual_status": actual_status,
                "actual_body": actual_body,
                "expected_status": expected_status,
                "expected_body": expected_body,
            })
            print("  FAIL  seq=%-3s type=%-18s wave=%-6s: %s" % (seq, etype, wave, err))

    client.close()

    print("=" * 60)
    print("RESULTS: %d passed, %d failed, %d total" % (passed, failed, passed + failed))

    if failures:
        print()
        print("FAILURES:")
        for f in failures:
            print("  seq=%s type=%s: %s" % (f["seq"], f["type"], f["error"]))
            if isinstance(f["actual_body"], dict):
                print("    actual:   %s" % json.dumps(f["actual_body"], indent=2))
            else:
                print("    actual:   %s" % f["actual_body"])
            print("    expected: %s" % json.dumps(f["expected_body"], indent=2))

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
