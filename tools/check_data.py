#!/usr/bin/env python3
"""Check the generated data: everything stays fake, the privacy floor holds,
and the files agree with each other. Exit code 0 means every check passed.

    python tools/check_data.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
FLOOR = 5
failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)


def rows(rel: str) -> list[dict]:
    with (DATA / rel).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def jl(rel: str) -> list[dict]:
    return [json.loads(line) for line in (DATA / rel).read_text(encoding="utf-8").splitlines() if line.strip()]


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")

# 1. Every email address in every file uses a reserved example domain, and every
#    phone number is in the fictional 555-0100..0199 range.
for path in sorted(DATA.rglob("*")):
    if path.is_dir() or path.suffix not in (".csv", ".json", ".jsonl", ".md"):
        continue
    text = path.read_text(encoding="utf-8")
    for m in EMAIL.finditer(text):
        check(bool(SAFE_DOMAIN.search(m.group(1))), f"{path.name}: non-example email {m.group(0)}")
    for m in PHONE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        check(digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 555-01xx: {m.group(0)}")
    for m in re.finditer(r"(?<![\w.-])\+?1?\d{10}(?![\w.-])", text):  # phone numbers written without separators
        digits = m.group(0)[-10:]
        check(digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 555-01xx: {m.group(0)}")

# 2. Places, rewards and businesses line up.
places = json.loads((DATA / "shared/places.json").read_text(encoding="utf-8"))
rewards = json.loads((DATA / "shared/rewards.json").read_text(encoding="utf-8"))
businesses = rows("shared/businesses.csv")
place_ids = {p["id"] for p in places}
check(all(r["place_id"] in place_ids for r in rewards), "rewards: unknown place_id")
check({b["place_id"] for b in businesses if b["partner_status"] == "partner"} == place_ids, "businesses: partner/place mismatch")

# 3. The app's privacy floor holds in the vouch stats (api-contract §3).
stats = json.loads((DATA / "impact/place_vouch_stats.json").read_text(encoding="utf-8"))
for s in stats:
    if s["vouch_count"] < FLOOR:
        check(all(s[k] is None for k in s if k not in ("place_id", "place_name", "snapshot_date", "vouch_count")),
              f"stats {s['place_name']}: details shown below the floor")
        continue
    check(abs(s["recommend_yes_pct"] + s["recommend_meh_pct"] + s["recommend_no_pct"] - 100) <= 2, f"stats {s['place_name']}: pct sum")
    trend = s["trend"]["impact"]
    shown = sum(t["vouches"] for t in trend if t["avg"] is not None)
    for dim, series in s["trend"].items():
        for t in series:
            if t["vouches"] < FLOOR:
                check(t["avg"] is None, f"stats {s['place_name']} {dim} {t['month']}: avg shown under 5 vouches")
    hidden = s["vouch_count"] - shown
    check(not (1 <= hidden <= 4), f"stats {s['place_name']}: hidden remainder of {hidden} could be worked out")

# 4. Small counts are withheld on per-place and per-sponsor cuts.
for r in rows("impact/partner_monthly.csv"):
    for k in ("redemptions_used", "check_ins"):
        if r[k] != "":
            check(not (0 < int(r[k]) < FLOOR), f"partner_monthly {r['place_name']} {r['month']}: {k}={r[k]}")
for r in rows("impact/sponsor_monthly.csv"):
    if r["funded_rewards_redeemed"] != "":
        check(not (0 < int(r["funded_rewards_redeemed"]) < FLOOR), f"sponsor_monthly {r['sponsor_id']} {r['month']}: small count")

# 5. Donor summaries match the gift log.
gifts = rows("fundraising/gifts.csv")
by_donor = defaultdict(list)
for g in gifts:
    by_donor[g["donor_id"]].append(g)
for d in rows("fundraising/donors.csv"):
    gs = by_donor[d["donor_id"]]
    check(len(gs) == int(d["gift_count"]), f"donor {d['donor_id']}: gift_count")
    check(sum(int(g["amount_usd"]) for g in gs) == int(d["total_given_usd"]), f"donor {d['donor_id']}: total")
    check(min(g["date"] for g in gs) == d["first_gift_date"] and max(g["date"] for g in gs) == d["last_gift_date"], f"donor {d['donor_id']}: dates")

# 6. Redemptions point at real rewards and places; codes use the app's alphabet and
#    spell nothing on the generator's blocklist.
import importlib.util
_spec = importlib.util.spec_from_file_location("generate_data", Path(__file__).resolve().parent / "generate_data.py")
_gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gen)
reward_place = {r["id"]: r["place_id"] for r in rewards}
code_re = re.compile(r"^QW-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{4}$")
for r in rows("privacy/redemptions.csv"):
    check(reward_place.get(r["reward_id"]) == r["place_id"], f"redemption {r['redemption_id']}: reward/place mismatch")
    check(bool(code_re.match(r["code"])), f"redemption {r['redemption_id']}: bad code {r['code']}")
    check(not any(w in r["code"][3:] for w in _gen.BLOCKED_IN_CODES), f"redemption {r['redemption_id']}: blocked code {r['code']}")

# 7. Answer keys cover their inputs, and every planted value really is in the text.
inbox = jl("org-ops/inbox.jsonl")
labels = rows("org-ops/answer-keys/inbox_labels.csv")
check({m["message_id"] for m in inbox} == {l["message_id"] for l in labels}, "inbox labels don't match messages")
texts = {t["response_id"]: t["text"] for t in jl("privacy/survey_free_text.jsonl")}
for k in jl("privacy/answer-keys/free_text_pii.jsonl"):
    for item in k["pii"]:
        check(item["value"] in texts.get(k["response_id"], ""), f"free text {k['response_id']}: planted value missing")

# 8. Sponsors: event tables, funded rewards and monthly rows fall inside the time each
#    sponsor was active, and the renewal email routes to the relationship owner.
sponsors = {s["sponsor_id"]: s for s in rows("shared/sponsors.csv")}
SIM_START, SIM_END = "2025-12-01", "2026-11-30"


def window(s):
    end = min(s["renewal_date"], SIM_END) if s["status"] == "lapsed" else SIM_END
    return max(s["start_date"], SIM_START), end


for s in sponsors.values():
    check(s["start_date"] < s["renewal_date"], f"sponsor {s['sponsor_id']}: renewal before start")
for e in rows("impact/events.csv"):
    for sid in filter(None, e["sponsor_ids"].split(";")):
        check(sid in sponsors, f"event {e['event_id']}: unknown sponsor {sid}")
        if sid in sponsors:
            a, b = window(sponsors[sid])
            check(a <= e["date"] <= b, f"event {e['event_id']}: {sid} wasn't a sponsor on {e['date']}")
for r in rows("impact/sponsor_monthly.csv"):
    a, b = window(sponsors[r["sponsor_id"]])
    check(a[:7] <= r["month"] <= b[:7], f"sponsor_monthly {r['sponsor_id']} {r['month']}: outside the sponsorship")
for r in rows("impact/sponsor_funded_rewards.csv"):
    check(sponsors[r["sponsor_id"]]["status"] != "lapsed", f"funded reward {r['reward_id']}: lapsed sponsor")
    check(r["reward_id"] in reward_place, f"funded reward {r['reward_id']}: unknown reward")
by_email = {s["contact_email"]: s for s in sponsors.values()}
label_by_id = {l["message_id"]: l for l in labels}
for m in inbox:
    if m["subject"] == "Renewal and numbers":
        s = by_email.get(m["from_email"])
        check(s is not None and label_by_id[m["message_id"]]["owner_role"] == s["relationship_owner_role"],
              f"inbox {m['message_id']}: renewal should route to the sponsor's relationship owner")

# Extension checks: each tools/ext/check_*.py has check(data_dir) -> list of problems.
import importlib.util
for _p in sorted((Path(__file__).resolve().parent / "ext").glob("check_*.py")):
    _spec = importlib.util.spec_from_file_location(_p.stem, _p)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    failures.extend(f"{_p.stem[6:]}: {m}" for m in _mod.check(DATA))

manifest = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
print("counts:", json.dumps(manifest["counts"]))
print(f"places under the floor: {sum(1 for s in stats if s['vouch_count'] < FLOOR)}; "
      f"inbox categories: {dict(Counter(l['category'] for l in labels))}")
if failures:
    print(f"\n{len(failures)} problem(s):")
    for f in failures[:50]:
        print(" -", f)
    sys.exit(1)
print("All checks passed.")
