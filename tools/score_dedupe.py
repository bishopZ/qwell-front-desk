#!/usr/bin/env python3
"""Score a team's de-duplication of the Track 2 platform exports.

    python tools/score_dedupe.py my_duplicates.csv

Input: a CSV of the export rows your prototype flags as duplicates, with a header row and
at least these columns:
- `platform`: `actblue` or `betterunite` (any case; "ActBlue for Charities" also works).
- `platform_id`: the export's own id (`receipt_id` in the ActBlue-style file,
  `transaction_id` in the BetterUnite-style file).
- `file_line` (optional): the line number in the export file, header = line 1. Give it when
  the same id appears on two lines, so the scorer knows which one you flagged.
- `duplicate` (optional): if present, only rows where it is yes/true/1/duplicate count. This
  lets you pass in a full list of every export row with your decision on each.
Other columns are ignored.

What it checks, against the answer key in data/fundraising/track2/answer-keys/:
- Each gift that appears more than once across the two exports is flagged exactly once, so
  the gift is counted once and thanked once.
- No row that is a real, separate gift is flagged.

It prints counts only, so it doesn't give the answers away. Exit code 0: every duplicate is
caught and nothing else is flagged (PASS). 1: otherwise (FAIL). 2: the input can't be read.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = ROOT / "data" / "fundraising" / "track2" / "answer-keys" / "export_crosswalk.csv"
TRUTHY = {"yes", "y", "true", "1", "duplicate", "dup", "x"}


def norm_platform(s):
    s = (s or "").strip().lower()
    if s.startswith("actblue") or s == "ab":
        return "actblue"
    if s.startswith("better") or s == "bu":
        return "betterunite"
    return s


def load_key(path=KEY):
    """Return (rows, groups). groups: list of sets of (platform, id, line) that are one gift."""
    rows = list(csv.DictReader(open(path, encoding="utf-8", newline="")))
    by_ref = {(r["platform"], r["platform_id"]): r for r in rows}
    groups = []
    for r in rows:
        status = r["status"]
        if status == "alex_story_duplicate":
            twins = {(x["platform"], x["platform_id"], int(x["file_line"]))
                     for x in rows if x["platform"] == r["platform"] and x["platform_id"] == r["platform_id"]}
            groups.append(twins)
        elif status == "cross_platform_duplicate":
            other_id = r["note"].rsplit(" ", 1)[-1]
            other = by_ref.get(("actblue", other_id)) or by_ref.get(("betterunite", other_id))
            pair = {(r["platform"], r["platform_id"], int(r["file_line"]))}
            if other:
                pair.add((other["platform"], other["platform_id"], int(other["file_line"])))
            groups.append(pair)
    return rows, groups


def score(flags, key_path=KEY):
    """flags: list of dicts with platform, platform_id and optional file_line.
    Returns (passed, report_lines)."""
    rows, groups = load_key(key_path)
    known = {(r["platform"], r["platform_id"]): [] for r in rows}
    for r in rows:
        known[(r["platform"], r["platform_id"])].append(int(r["file_line"]))

    flagged = set()
    unknown = 0
    for f in flags:
        p, pid = norm_platform(f.get("platform")), (f.get("platform_id") or "").strip()
        if (p, pid) not in known:
            unknown += 1
            continue
        line = (f.get("file_line") or "").strip()
        lines = known[(p, pid)]
        if line.isdigit() and int(line) in lines:
            flagged.add((p, pid, int(line)))
        else:
            # No usable line number: count it as flagging the last occurrence of that id.
            flagged.add((p, pid, max(lines)))

    in_groups = set().union(*groups) if groups else set()
    caught = sum(1 for g in groups if len(g & flagged) == 1)
    over = sum(1 for g in groups if len(g & flagged) > 1)
    false_flags = len(flagged - in_groups)

    report = [
        f"Gifts listed more than once: {len(groups)}. Flagged exactly once: {caught}.",
        f"Flagged on every copy (the gift would vanish): {over}.",
        f"Separate gifts wrongly flagged as duplicates: {false_flags}.",
    ]
    if unknown:
        report.append(f"Rows not found in either export (check platform and id): {unknown}.")
    passed = caught == len(groups) and over == 0 and false_flags == 0
    report.append("PASS" if passed else "FAIL")
    return passed, report


def read_flags(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = {c.strip().lower(): c for c in (reader.fieldnames or [])}
        if "platform" not in cols or "platform_id" not in cols:
            raise ValueError("the CSV needs `platform` and `platform_id` columns")
        out = []
        for r in reader:
            r = {k.strip().lower(): (v or "") for k, v in r.items() if k}
            if "duplicate" in r and r["duplicate"].strip().lower() not in TRUTHY:
                continue
            out.append(r)
        return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        flags = read_flags(argv[1])
    except (OSError, ValueError) as e:
        print(f"Can't read {argv[1]}: {e}")
        return 2
    passed, report = score(flags)
    print("\n".join(report))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
