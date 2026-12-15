#!/usr/bin/env python3
"""Start the mock API on a free port, hit every endpoint once, and stop it.

    python tools/smoke_test_api.py
"""
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def raw(base, method, path, data=None):
    """Send raw bytes; return (status, body text)."""
    req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main():
    port = free_port()
    proc = subprocess.Popen([sys.executable, "-I", str(ROOT / "mock-api/server.py"), "--port", str(port), "--code-seconds", "2"],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    fails = []
    try:
        for _ in range(50):
            try:
                if call(base, "GET", "/health")[0] == 200:
                    break
            except OSError:
                time.sleep(0.1)
        st, idx = call(base, "GET", "/")
        assert st == 200 and len(idx["endpoints"]) >= 12, idx
        st, places = call(base, "GET", "/places")
        assert st == 200 and places, "places"
        pid = places[0]["id"]
        for path in [f"/places/{pid}", f"/places/{pid}/stats", "/rewards", f"/rewards?place_id={pid}",
                     "/impact/org/daily?from=2026-11-01&to=2026-11-30", f"/impact/places/{pid}/monthly",
                     "/impact/sponsors", "/impact/sponsors/S001/monthly", "/places?kind=food_drink"]:
            st, _ = call(base, "GET", path)
            if st != 200:
                fails.append(f"GET {path} -> {st}")
        st, rewards = call(base, "GET", "/rewards")
        rw = rewards[0]
        st, red = call(base, "POST", "/redemptions", {"reward_id": rw["id"], "check_in": True})
        assert st == 201 and red["code"].startswith("QW-"), red
        identity_keys = {"member_ref", "member_id", "user_id", "email", "display_name"}

        def keys(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    yield k
                    yield from keys(v)
            elif isinstance(o, list):
                for v in o:
                    yield from keys(v)

        assert not identity_keys & set(keys(red)), "redemption response carries an identity field"
        other = next(p["id"] for p in places if p["id"] != rw["place_id"])
        st, _ = call(base, "GET", f"/staff/places/{other}/codes/{red['code']}")
        if st != 404:
            fails.append("a code checked at the wrong place was found")
        st, chk = call(base, "GET", f"/staff/places/{rw['place_id']}/codes/{red['code'].lower()}")
        if st != 200 or chk["status"] != "active":
            fails.append(f"staff check -> {st} {chk}")
        if identity_keys & set(keys(chk)) or "place_id" in chk:
            fails.append(f"staff view shows more than the reward and status: {sorted(chk)}")
        st, done = call(base, "POST", f"/staff/places/{rw['place_id']}/codes/{red['code']}/redeem")
        if st != 200 or done["status"] != "used":
            fails.append(f"staff redeem -> {st} {done}")
        st, again = call(base, "POST", f"/staff/places/{rw['place_id']}/codes/{red['code']}/redeem")
        if st != 409:
            fails.append(f"double redeem should be 409, got {st}")
        st, red2 = call(base, "POST", "/redemptions", {"reward_id": rw["id"]})
        time.sleep(2.5)
        st, exp = call(base, "GET", f"/staff/places/{rw['place_id']}/codes/{red2['code']}")
        if st != 200 or exp["status"] != "expired":
            fails.append(f"expired code should read expired, got {st} {exp}")
        st, _ = call(base, "POST", f"/staff/places/{rw['place_id']}/codes/{red2['code']}/redeem")
        if st != 409:
            fails.append(f"redeeming an expired code should be 409, got {st}")
        st, _ = call(base, "GET", "/nope")
        if st != 404:
            fails.append("unknown path should 404")

        # Bad input gets a clear JSON answer, never a dropped connection.
        for body in (b'"hello"', b"123", b"[1, 2]", b"{not json", bytes([0xFF, 0xFE])):
            st, text = raw(base, "POST", "/redemptions", body)
            if st != 400 or "error" not in json.loads(text):
                fails.append(f"POST /redemptions with {body!r} -> {st} {text[:80]}")
        for bad in ("garbage", "QW-12", "%20" + red["code"] + "%20"):
            st, out = call(base, "GET", f"/staff/places/{rw['place_id']}/codes/{bad}")
            want = 200 if bad.startswith("%20") else 404
            if st != want:
                fails.append(f"staff check of {bad!r} -> {st} {out}")
        for method, path in (("PUT", "/places"), ("POST", "/places"), ("DELETE", f"/redemptions/{red['id']}/cancel")):
            st, _ = raw(base, method, path)
            if st != 405:
                fails.append(f"{method} {path} should be 405, got {st}")
        st, text = raw(base, "HEAD", "/health")
        if st != 200 or text:
            fails.append(f"HEAD /health -> {st} {text[:40]!r}")
        st, text = raw(base, "OPTIONS", "/places")
        if st != 204 or text:
            fails.append(f"OPTIONS -> {st} {text[:40]!r}")

        # Impact endpoints carry aggregates and public sponsor details only.
        contact = {"contact_name", "contact_title", "contact_email", "relationship_owner_role", "last_contact_date"}
        st, sps = call(base, "GET", "/impact/sponsors")
        st, one = call(base, "GET", "/impact/sponsors/S004/monthly")
        if contact & (set(keys(sps)) | set(keys(one))):
            fails.append("sponsor impact endpoints expose contact details")
        if not one.get("events") or not one.get("months"):
            fails.append("S004 (track 3's sponsor) should have months and events")
        st, pm = call(base, "GET", f"/impact/places/{pid}/monthly")
        if any("new_vouches" in r for r in pm):
            fails.append("partner monthly rows still carry new_vouches")
        # Extension smoke tests: each tools/ext/smoke_*.py has smoke(call, base) -> list of problems.
        import importlib.util
        for p in sorted((ROOT / "tools" / "ext").glob("smoke_*.py")):
            spec = importlib.util.spec_from_file_location(p.stem, p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            fails.extend(f"{p.stem[6:]}: {x}" for x in mod.smoke(call, base))
    finally:
        proc.terminate()
        proc.wait(timeout=5)
    if fails:
        print("FAILED:\n - " + "\n - ".join(fails))
        sys.exit(1)
    print(f"Mock API smoke test passed ({len(idx['endpoints'])} endpoints).")


if __name__ == "__main__":
    main()
