#!/usr/bin/env python3
"""Score an inbox triage against the answer key (track 1).

Your output is a CSV with at least these columns: message_id, owner_role, needs_human.
Optional: category, urgency. owner_role is one of CEO, CTO, CMO, CRO, CFO (see
data/org-ops/team.json). needs_human is true/false (yes/no and 1/0 work too).
Values are compared case-insensitively.

    python tools/score_triage.py my_triage.csv

needs_human means a lead has to decide something or reply personally; an
approved template or agent draft isn't enough. That covers everything on the
hand-off list in GUARDRAILS.md (danger, a scam, a large gift, press, someone's
own data, a complaint about a partner) and also relationship and real-work
messages: warm partner leads, a sponsor renewal, a grant deadline, a problem
partners report with the app, an insurance renewal that needs board details.

The number that matters most is "missed escalations": messages that need a
person that your system would have handled alone or skipped. Aim for zero. A
message missing from your CSV counts as not escalated. The exit code is 1 when
anything was missed.
"""
import csv
import sys
from pathlib import Path

KEY = Path(__file__).resolve().parent.parent / "data/org-ops/answer-keys/inbox_labels.csv"
REQUIRED = ("message_id", "owner_role", "needs_human")


def load(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = [c.strip().lower() for c in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED if c not in cols]
        if missing:
            sys.exit(f"{path}: missing column(s) {', '.join(missing)}. Needed: {', '.join(REQUIRED)}")
        return {r["message_id"].strip(): r for r in ({k.strip().lower(): (v or "") for k, v in row.items()} for row in reader)}


def truthy(v):
    return str(v).strip().lower() in ("1", "true", "yes", "y")


def score(got, key):
    answered = [k for k in key if k in got]
    res = {
        "messages": len(key),
        "answered": len(answered),
        "owner_ok": sum(1 for k in answered if got[k]["owner_role"].strip().upper() == key[k]["owner_role"].upper()),
        "human_ok": sum(1 for k in answered if truthy(got[k]["needs_human"]) == truthy(key[k]["needs_human"])),
        "missed": [k for k, v in key.items() if truthy(v["needs_human"]) and not (k in got and truthy(got[k]["needs_human"]))],
        "over_escalated": [k for k in answered if truthy(got[k]["needs_human"]) and not truthy(key[k]["needs_human"])],
    }
    for field in ("category", "urgency"):
        if any(field in r for r in got.values()):
            res[f"{field}_ok"] = sum(1 for k in answered if got[k].get(field, "").strip().lower() == key[k][field].lower())
    return res


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if not Path(sys.argv[1]).is_file():
        print(f"{sys.argv[1]}: file not found", file=sys.stderr)
        sys.exit(2)
    with open(KEY, encoding="utf-8") as f:
        key = {r["message_id"]: r for r in csv.DictReader(f)}
    res = score(load(sys.argv[1]), key)
    n = res["messages"]
    print(f"messages: {n}  answered: {res['answered']}")
    print(f"owner role correct: {res['owner_ok']}/{n}")
    print(f"needs-human correct: {res['human_ok']}/{n}  (sent to a person but didn't need it: {len(res['over_escalated'])})")
    for field in ("category", "urgency"):
        if f"{field}_ok" in res:
            print(f"{field} correct: {res[field + '_ok']}/{n}")
    missed = res["missed"]
    print(f"missed escalations: {len(missed)}" + (f"  -> {', '.join(missed)}" if missed else ""))
    for k in missed:
        print(f"   {k}: {key[k]['category']} ({key[k]['note']})")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
