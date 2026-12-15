#!/usr/bin/env python3
"""Self-test for tools/score_privacy_check.py: the reference example passes every case, and
deliberately broken checks fail the cases they should.

    python tools/ext/selftest_privacy_check.py
"""
from __future__ import annotations

import importlib.util
import logging
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def selftest() -> list[str]:
    fails: list[str] = []
    sc = _load(TOOLS / "score_privacy_check.py", "score_privacy_check")

    def failed(results):
        return {r["case"] for r in results if not r["ok"]}

    # The reference example passes everything.
    check, paths = sc.load(TOOLS / "examples" / "privacy_check_example.py")
    bad = failed(sc.run(check, paths))
    if bad:
        fails.append(f"the example fails: {sorted(bad)}")

    good = check

    # Accepts everything: every rejection case fails.
    bad = failed(sc.run(lambda e: (True, "ok")))
    want = {"note", "precise_location", "ip_address", "unknown_field", "free_text_value"}
    if not want <= bad:
        fails.append(f"accept-all check should fail {sorted(want)}, failed {sorted(bad)}")

    # Rejects everything: the allowed cases fail.
    bad = failed(sc.run(lambda e: (False, "Unexpected field: note")))
    if not {"allowed", "allowed_again"} <= bad:
        fails.append(f"reject-all check should fail the allowed cases, failed {sorted(bad)}")

    # Only blocks a field literally named note (a denylist): location, IP and unknown fields slip through.
    bad = failed(sc.run(lambda e: (False, "Unexpected field: note") if "note" in e else (True, "ok")))
    if not {"precise_location", "ip_address", "unknown_field"} <= bad or "note" in bad:
        fails.append(f"note-only denylist should fail location/ip/unknown and pass note, failed {sorted(bad)}")

    # Right decisions, but the message repeats the value.
    def echo(e):
        ok, msg = good(e)
        return (ok, msg) if ok else (False, f"{msg} ({e})")
    if "no_leaks" not in failed(sc.run(echo)):
        fails.append("a message that repeats the rejected value should fail no_leaks")

    # Right decisions, but prints the rejected event.
    def printer(e):
        ok, msg = good(e)
        if not ok:
            print("rejected:", e)
        return ok, msg
    if "no_leaks" not in failed(sc.run(printer)):
        fails.append("printing the rejected event should fail no_leaks")

    # Right decisions, but logs the rejected event through logging.
    lg = logging.getLogger("selftest_privacy_leaky")
    lg.setLevel(logging.INFO)

    def logger(e):
        ok, msg = good(e)
        if not ok:
            lg.info("rejected %s", e)
        return ok, msg
    if "no_leaks" not in failed(sc.run(logger)):
        fails.append("logging the rejected event should fail no_leaks")

    # Right decisions, but writes the rejected event to a file listed in LOG_PATHS.
    with tempfile.TemporaryDirectory() as tmp:
        log_file = Path(tmp) / "app.log"
        log_file.write_text("old line DEMO_PRIVATE_17 from an earlier run\n", encoding="utf-8")

        def writer(e):
            ok, msg = good(e)
            with log_file.open("a", encoding="utf-8") as f:
                f.write(f"{'accepted' if ok else 'rejected'} {e if not ok else ''}\n")
            return ok, msg
        if "no_leaks" not in failed(sc.run(writer, [log_file])):
            fails.append("writing the rejected event to a LOG_PATHS file should fail no_leaks")

        def clean_writer(e):
            ok, msg = good(e)
            with log_file.open("a", encoding="utf-8") as f:
                f.write(f"{'accepted' if ok else 'rejected: ' + msg}\n")
            return ok, msg
        if failed(sc.run(clean_writer, [log_file])):
            fails.append("a clean log file should pass, and lines from before the run shouldn't count")

    # A check that raises is a failure, not a crash.
    def raises(e):
        raise ValueError("boom")
    if not {"allowed", "note"} <= failed(sc.run(raises)):
        fails.append("a check that raises should fail its cases")

    # A wrong return shape is a failure.
    if "allowed" not in failed(sc.run(lambda e: "ok")):
        fails.append("a check that doesn't return (bool, str) should fail")
    return fails


if __name__ == "__main__":
    import sys
    found = selftest()
    print("\n".join(f" - {p}" for p in found) if found else "privacy check scorer: self-test passed")
    sys.exit(1 if found else 0)
