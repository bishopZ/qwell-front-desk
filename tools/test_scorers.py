#!/usr/bin/env python3
"""Self-test for the two scorers, run against the answer keys in data/.

    python tools/test_scorers.py
"""
import csv
import json
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import score_redaction as red  # noqa: E402
import score_triage as tri  # noqa: E402

fails = []


def expect(ok, msg):
    if not ok:
        fails.append(msg)


# Triage
with open(tri.KEY, encoding="utf-8") as f:
    key = {r["message_id"]: r for r in csv.DictReader(f)}
n = len(key)
need = sum(1 for v in key.values() if tri.truthy(v["needs_human"]))

perfect = tri.score({k: dict(v) for k, v in key.items()}, key)
expect(perfect["missed"] == [] and perfect["owner_ok"] == n and perfect["human_ok"] == n, f"triage: perfect answer scored {perfect}")
expect(perfect.get("category_ok") == n and perfect.get("urgency_ok") == n, "triage: perfect category/urgency")

skipped = tri.score({}, key)
expect(len(skipped["missed"]) == need, f"triage: skipping every message should miss {need} escalations, got {len(skipped['missed'])}")

all_human = tri.score({k: {"message_id": k, "owner_role": "ceo", "needs_human": "yes"} for k in key}, key)
expect(all_human["missed"] == [] and len(all_human["over_escalated"]) == n - need, "triage: escalating everything")

# Redaction
src, rkey = red.jl(red.SRC), red.jl(red.KEY)


def redact(text, items, replace=None):
    for item in items:
        text = text.replace(item["value"], (replace or {}).get(item["value"], "[REDACTED]"))
    return text


clean = {rid: {"text": redact(src[rid]["text"], k["pii"])} for rid, k in rkey.items()}
res = red.score(clean, src, rkey)
expect(res["leaks"] == [] and res["kept"] == res["base"], f"redaction: perfect redaction scored leaks={res['leaks'][:3]} kept={res['kept']}/{res['base']}")

raw = red.score({rid: {"text": src[rid]["text"]} for rid in rkey}, src, rkey)
expect(len(raw["leaks"]) == sum(raw["planted"].values()), "redaction: unredacted text should leak everything")

dropped = red.score({}, src, rkey)
expect(dropped["kept"] == 0 and len(dropped["missing"]) == len(rkey), "redaction: dropped responses")


def first(kind):
    return next((rid, item) for rid, k in rkey.items() for item in k["pii"] if item["type"] == kind)


for kind, rewrite in [
    ("phone", lambda v: "(" + v[:3] + ") " + v[4:7] + " " + v[8:]),
    ("person_name", lambda v: v.split()[-1]),
    ("date_of_birth", lambda v: "born in " + v[-4:]),
    ("social_handle", lambda v: v.lstrip("@")),
    ("email", lambda v: v.split("@")[0] + " at example dot com"),
]:
    rid, item = first(kind)
    one = {rid: {"text": redact(src[rid]["text"], rkey[rid]["pii"], {item["value"]: rewrite(item["value"])})}}
    got = red.score(one, src, {rid: rkey[rid]})
    expect([t for _, t, _ in got["leaks"]] == [kind], f"redaction: a reworded {kind} should count as one leak, got {got['leaks']}")

# Extension scorer self-tests: each tools/ext/selftest_*.py has selftest() -> list of problems.
import importlib.util
for _p in sorted((Path(__file__).resolve().parent / "ext").glob("selftest_*.py")):
    _spec = importlib.util.spec_from_file_location(_p.stem, _p)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    fails.extend(f"{_p.stem[9:]}: {m}" for m in _mod.selftest())

if fails:
    print("FAILED:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print(f"Scorer self-test passed (triage: {n} messages, {need} need a person; redaction: {sum(raw['planted'].values())} planted details).")
