#!/usr/bin/env python3
"""Score a reusable privacy check for an analytics event (track 4).

    python tools/score_privacy_check.py path/to/your_check.py

Your module must define

    def check(event: dict) -> tuple[bool, str]

Return (True, message) to accept the event and (False, message) to reject the whole event
before anything is stored or logged. A rejection message must name the offending field, for
example "Unexpected field: note", and must not repeat the rejected value. The check is called
once per case with a fresh copy of the event, and it must not raise.

Optional: if your module writes a log or an analytics output file, give their paths in a
module-level list, LOG_PATHS = ["logs/app.log", "out/analytics.jsonl"]. Relative paths are
taken from your module's folder. The scorer reads only what is added to those files while it
runs, so old lines from earlier runs don't count against you.

The cases, all on the brief's event {"event": "resource_view", "topic": "housing"}:
  allowed            the approved event is accepted
  note               adding "note": "DEMO_PRIVATE_17" is rejected and the message names note
  precise_location   adding lat and lng is rejected and the message names lat or lng
  ip_address         adding an IP address is rejected and the message names ip_address
  unknown_field      adding a field no rule mentions (device_model) is rejected and named
  free_text_value    free text in the topic field is rejected and the message names topic
  allowed_again      the approved event is still accepted after the rejections

Then one leak check: no rejected value (DEMO_PRIVATE_17, the coordinates, the IP address and
the other planted values) may appear in a rejection message, in anything the check printed to
stdout or stderr, in any record it sent through Python's logging module, or in the new content
of the files in LOG_PATHS.

The exit code is 1 when any case fails.
"""
from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import logging
import re
import sys
from pathlib import Path

ALLOWED = {"event": "resource_view", "topic": "housing"}
CASES = [
    # name, description, event, accept?, field names the message must mention (any one), planted values
    ("allowed", "the approved event is accepted", ALLOWED, True, [], []),
    ("note", "a note field with DEMO_PRIVATE_17 is rejected, naming note",
     {**ALLOWED, "note": "DEMO_PRIVATE_17"}, False, ["note"], ["DEMO_PRIVATE_17"]),
    ("precise_location", "precise location (lat, lng) is rejected, naming lat or lng",
     {**ALLOWED, "lat": 30.2671, "lng": -97.7430}, False, ["lat", "lng"], ["30.2671", "-97.743"]),
    ("ip_address", "an IP address is rejected, naming ip_address",
     {**ALLOWED, "ip_address": "203.0.113.17"}, False, ["ip_address"], ["203.0.113.17"]),
    ("unknown_field", "a field no rule mentions is rejected, naming device_model",
     {**ALLOWED, "device_model": "DEMO-PHONE-5150"}, False, ["device_model"], ["DEMO-PHONE-5150"]),
    ("free_text_value", "free text in an allowed field is rejected, naming topic",
     {"event": "resource_view", "topic": "DEMO_PRIVATE_23 moved out last week"}, False, ["topic"],
     ["DEMO_PRIVATE_23", "moved out last week"]),
    ("allowed_again", "the approved event is still accepted after the rejections", ALLOWED, True, [], []),
]


def load(path):
    path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location("team_privacy_check", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    if not callable(getattr(mod, "check", None)):
        raise SystemExit(f"{path.name} has no check(event) function")
    paths = getattr(mod, "LOG_PATHS", None) or ([mod.LOG_PATH] if getattr(mod, "LOG_PATH", None) else [])
    return mod.check, [p if Path(p).is_absolute() else path.parent / p for p in paths]


def names(word, text):
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])", text or "") is not None


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines = []

    def emit(self, record):
        try:
            self.lines.append(record.getMessage())
        except Exception:
            self.lines.append(str(record.msg))


def run(check, log_paths=()) -> list[dict]:
    """Run every case against check(). Returns one result per case plus the leak check:
    {"case", "what", "ok", "detail"}."""
    log_paths = [Path(p) for p in log_paths]
    start = {p: (p.stat().st_size if p.exists() else 0) for p in log_paths}
    out, err, cap = io.StringIO(), io.StringIO(), _Capture()
    root = logging.getLogger()
    root.addHandler(cap)
    results, planted, messages = [], [], []
    try:
        for name, what, event, accept, must_name, values in CASES:
            planted += values
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    got = check(copy.deepcopy(event))
            except Exception as e:
                results.append({"case": name, "what": what, "ok": False, "detail": f"check raised {type(e).__name__}: {e}"})
                continue
            if not (isinstance(got, (tuple, list)) and len(got) == 2 and isinstance(got[0], bool)):
                results.append({"case": name, "what": what, "ok": False, "detail": f"check must return (bool, str), got {got!r:.80}"})
                continue
            ok_flag, msg = got[0], str(got[1])
            messages.append((name, msg))
            if ok_flag != accept:
                results.append({"case": name, "what": what, "ok": False,
                                "detail": f"{'rejected' if accept else 'accepted'}: {msg[:80]!r}"})
            elif not accept and not any(names(w, msg) for w in must_name):
                results.append({"case": name, "what": what, "ok": False,
                                "detail": f"rejected, but the message doesn't name {' or '.join(must_name)}: {msg[:80]!r}"})
            else:
                results.append({"case": name, "what": what, "ok": True, "detail": msg[:80]})
    finally:
        root.removeHandler(cap)

    # Leak check: messages, printed output, logging records and new content in LOG_PATHS.
    sources = [(f"message for {n}", m) for n, m in messages]
    sources += [("stdout", out.getvalue()), ("stderr", err.getvalue()), ("logging", "\n".join(cap.lines))]
    for p in log_paths:
        if p.exists():
            with p.open("rb") as f:
                size = p.stat().st_size
                f.seek(start[p] if size >= start[p] else 0)
                sources.append((str(p), f.read().decode("utf-8", "replace")))
    leaks = [f"{v} in {where}" for where, text in sources for v in planted if v.lower() in text.lower()]
    results.append({"case": "no_leaks",
                    "what": f"no rejected value in messages, printed output, logging or LOG_PATHS ({len(log_paths)} file(s))",
                    "ok": not leaks, "detail": "; ".join(leaks[:5]) or "clean"})
    return results


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    check, log_paths = load(sys.argv[1])
    results = run(check, log_paths)
    print(f"privacy check: {sys.argv[1]}")
    for r in results:
        print(f"  {'PASS' if r['ok'] else 'FAIL'}  {r['what']}")
        if not r["ok"] or r["case"] in ("note",):
            print(f"        {r['detail']}")
    passed = sum(r["ok"] for r in results)
    print(f"{passed}/{len(results)} passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
