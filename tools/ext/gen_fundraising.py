#!/usr/bin/env python3
"""Track 2 (Revenue and Community Manager Agents) data: writes data/fundraising/track2/.

Runs after the core files exist and reads them from disk. Uses its own random stream
(seed 20261214 + 301), never the wall clock, so two runs give byte-identical files.

    python tools/ext/gen_fundraising.py
"""
import csv
import datetime as dt
import json
import random
import re
from pathlib import Path

OFFSET = 301
EXPORT_START = "2026-09-01"
ALEX = {"donor_id": "D-ALEX", "first": "Alex", "last": "Reyes", "email": "alex.reyes@example.net", "zip": "78702"}
# Alex's gifts, matching data/story/alex_timeline.jsonl (AX-02, AX-09, AX-16).
ALEX_GIFTS = [("DEMO-AX-1103", "2026-11-03T12:14:00-06:00", 1), ("DEMO-AX-1201", "2026-12-01T06:12:00-06:00", 2),
              ("DEMO-AX-0103", "2027-01-03T06:12:00-06:00", 3)]

# Prospects that are not in data/shared/businesses.csv (the three from the team's draft brief).
EXTRA_BUSINESSES = [
    {"business_id": "BX01", "name": "Juniper Co-op", "kind": "shop", "subtype": "Grocery co-op", "city": "San Marcos",
     "neighborhood": "", "zip": "78666", "website": "https://juniper-co-op.example", "public_email": "hello@juniper-co-op.example",
     "public_phone": "512-555-0107", "employees_band": "21-50", "partner_status": "in_conversation",
     "source": "introduction from a QWELL board member",
     "notes": "Member-owned grocery. Runs a round-up-at-the-register program for local groups."},
    {"business_id": "BX02", "name": "Blue Lantern", "kind": "food_drink", "subtype": "Coffee and event space", "city": "Round Rock",
     "neighborhood": "", "zip": "78664", "website": "https://blue-lantern-rr.example", "public_email": "hello@blue-lantern-rr.example",
     "public_phone": "512-555-0163", "employees_band": "6-20", "partner_status": "in_conversation",
     "source": "volunteer met the owner at a small-business mixer",
     "notes": "Coffee shop with a back room it rents for community events."},
    {"business_id": "BX03", "name": "Cedar Studio", "kind": "services", "subtype": "Print and design studio", "city": "Austin",
     "neighborhood": "East Austin", "zip": "78702", "website": "https://cedar-studio-atx.example", "public_email": "hello@cedar-studio-atx.example",
     "public_phone": "512-555-0121", "employees_band": "1-5", "partner_status": "declined",
     "source": "chamber directory (sample)",
     "notes": "Small print shop. Asked QWELL to stop contacting them on 2026-12-08 (see prospect_notes.jsonl)."},
]


# --------------------------------------------------------------------------- helpers

def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


def offset_for(day):
    """America/Chicago: CDT (-05:00) from 2026-03-08 to 2026-10-31, CST (-06:00) otherwise in this window."""
    return "-05:00" if "2026-03-08" <= day < "2026-11-01" else "-06:00"


def stamp(day, h, m, s=0):
    return f"{day}T{h:02d}:{m:02d}:{s:02d}{offset_for(day)}"


def money(x):
    return f"{float(x):.2f}"


def fmt_num(v):
    if isinstance(v, float) and not v.is_integer():
        return f"{v:,.1f}"
    return f"{int(v):,}"


def next_tuesday_after_hold(day):
    d = dt.date.fromisoformat(day) + dt.timedelta(days=7)
    while d.weekday() != 1:
        d += dt.timedelta(days=1)
    return d.isoformat()


# --------------------------------------------------------------------------- numbers for program updates

def load_source(data_dir, rel):
    p = data_dir / rel
    if p.suffix == ".json":
        return json.loads(p.read_text(encoding="utf-8"))
    return read_csv(p)


def compute(data_dir, spec):
    rows = load_source(data_dir, spec["source_file"])
    flt = spec.get("filter", {})
    out = []
    for r in rows:
        ok = True
        for k, v in flt.items():
            if k == "date_from":
                ok = ok and r["date"] >= v
            elif k == "date_to":
                ok = ok and r["date"] <= v
            else:
                ok = ok and str(r.get(k)) == str(v)
        if ok:
            out.append(r)
    f, agg = spec["field"], spec["aggregation"]
    if agg == "count":
        return len(out)
    if agg == "count_distinct":
        return len(sorted({str(r[f]) for r in out}))
    if agg == "last":
        return int(sorted(out, key=lambda r: r["date"])[-1][f])
    total = sum(float(r[f]) for r in out)
    return int(total) if total.is_integer() else round(total, 1)


# --------------------------------------------------------------------------- 1. platform exports

def build_exports(rng, donors, gifts, out):
    eligible = sorted([g for g in gifts if g["date"] >= EXPORT_START and g["method"] in ("card", "ACH")],
                      key=lambda g: (g["date"], g["gift_id"]))
    platform = {}
    for d in sorted({g["donor_id"] for g in eligible}):
        platform[d] = "actblue" if rng.random() < 0.6 else "betterunite"
    designation = {}
    for d in sorted(platform):
        x = rng.random()
        designation[d] = 0 if x < 0.82 else (1 if x < 0.94 else 2)
    ab_des = ["General support", "GREATER app", "Resource navigation"]
    bu_fund = ["General Fund", "GREATER App Fund", "Resource Navigation Fund"]
    recurring_seen = {}
    for g in sorted(gifts, key=lambda g: (g["date"], g["gift_id"])):
        if g["recurring"] == "True":
            recurring_seen[g["gift_id"]] = recurring_seen.setdefault(("n", g["donor_id"]), 0) + 1
            recurring_seen[("n", g["donor_id"])] = recurring_seen[g["gift_id"]]
    used_ids = set()

    def new_id(prefix, digits):
        while True:
            v = prefix + "".join(str(rng.randint(0, 9)) for _ in range(digits))
            if v not in used_ids:
                used_ids.add(v)
                return v

    ab_rows, bu_rows, xwalk = [], [], []
    for g in eligible:
        d = donors[g["donor_id"]]
        hour = rng.randint(7, 21)
        at = stamp(g["date"], hour, rng.randint(0, 59), rng.randint(0, 59))
        rec = g["recurring"] == "True"
        gt = g["campaign"].startswith("Giving Tuesday")
        if platform[g["donor_id"]] == "actblue":
            if gt:
                ref = rng.choice(["gt26-email", "gt26-social", "gt26-text"])
            elif rec:
                ref = "monthly-web"
            else:
                ref = rng.choice(["web-donate", "newsletter", "pride-booth-qr", "event-qr", ""])
            payout = next_tuesday_after_hold(g["date"])
            ab_rows.append({
                "receipt_id": new_id("AB", 8), "date": at, "amount": money(g["amount_usd"]),
                "recurring": "monthly" if rec else "one-time",
                "recurrence_number": recurring_seen.get(g["gift_id"]) if rec else None,
                "donor_first_name": d["first_name"], "donor_last_name": d["last_name"], "donor_email": d["email"],
                "donor_zip": d["zip"], "designation": g["campaign"] if gt else ab_des[designation[g["donor_id"]]],
                "reference_code": ref, "receipt_status": "sent",
                "payout_date": payout if payout <= "2026-12-01" else None, "_gift": g["gift_id"]})
        else:
            if gt:
                page = "giving-tuesday-2026"
            elif rec:
                page = "monthly-circle"
            else:
                page = rng.choice(["qwell-general", "greater-beta-countdown", "qwell-general"])
            bu_rows.append({
                "transaction_id": new_id("BU-", 7), "created_at": at, "donor_name": f"{d['first_name']} {d['last_name']}",
                "email": d["email"], "amount_usd": money(g["amount_usd"]),
                "fund": g["campaign"] if gt else bu_fund[designation[g["donor_id"]]],
                "campaign_page": page, "recurring": "Yes" if rec else "No", "receipt_emailed": "Yes", "_gift": g["gift_id"]})

    # A few receipts that did not reach the donor.
    bounced = rng.sample(range(len(ab_rows)), 3)
    for i in sorted(bounced):
        ab_rows[i]["receipt_status"] = "bounced"
    for i in sorted(rng.sample(range(len(bu_rows)), 2)):
        bu_rows[i]["receipt_emailed"] = "No"

    # Planted: one core gift entered a second time on the other platform (a manual entry).
    dup_pool = [r for r in ab_rows if r["recurring"] == "one-time" and r["date"][:7] == "2026-10"
                and r["designation"] == "General support" and r["receipt_status"] == "sent"]
    src = rng.choice(dup_pool)
    h = int(src["date"][11:13])
    dup = {"transaction_id": new_id("BU-", 7), "created_at": stamp(src["date"][:10], min(h + 3, 23), int(src["date"][14:16]), 0),
           "donor_name": f"{src['donor_first_name']} {src['donor_last_name']}", "email": src["donor_email"],
           "amount_usd": src["amount"], "fund": "General Fund", "campaign_page": "manual-entry", "recurring": "No",
           "receipt_emailed": "Yes", "_gift": src["_gift"], "_dup": True}
    bu_rows.append(dup)

    # Alex (D-ALEX) on ActBlue for Charities. The same receipt id for DEMO-AX-1201 appears
    # twice: a later export was pasted under the first one and overlaps it by one row.
    alex_ids = {ref: new_id("AB", 8) for ref, _, _ in ALEX_GIFTS}

    def alex_row(ref, at, n, payout):
        return {"receipt_id": alex_ids[ref], "date": at, "amount": "25.00", "recurring": "monthly", "recurrence_number": n,
                "donor_first_name": ALEX["first"], "donor_last_name": ALEX["last"], "donor_email": ALEX["email"],
                "donor_zip": ALEX["zip"], "designation": "General support", "reference_code": ref, "receipt_status": "sent",
                "payout_date": payout, "_gift": None, "_alex": ref}

    first_export = ab_rows + [alex_row("DEMO-AX-1103", ALEX_GIFTS[0][1], 1, "2026-11-10"),
                              alex_row("DEMO-AX-1201", ALEX_GIFTS[1][1], 2, None)]
    first_export.sort(key=lambda r: (r["date"], r["receipt_id"]))
    second_export = [alex_row("DEMO-AX-1201", ALEX_GIFTS[1][1], 2, "2026-12-08"),
                     alex_row("DEMO-AX-0103", ALEX_GIFTS[2][1], 3, "2027-01-12")]
    ab_all = first_export + second_export
    bu_rows.sort(key=lambda r: (r["created_at"], r["transaction_id"]))

    ab_fields = ["receipt_id", "date", "amount", "recurring", "recurrence_number", "donor_first_name", "donor_last_name",
                 "donor_email", "donor_zip", "designation", "reference_code", "receipt_status", "payout_date"]
    bu_fields = ["transaction_id", "created_at", "donor_name", "email", "amount_usd", "fund", "campaign_page", "recurring",
                 "receipt_emailed"]
    write_csv(out / "platform-exports" / "actblue_charities_export.csv", ab_all, ab_fields)
    write_csv(out / "platform-exports" / "betterunite_export.csv", bu_rows, bu_fields)

    seen_alex = set()
    for i, r in enumerate(ab_all, start=2):
        if r.get("_alex"):
            status = "alex_story_duplicate" if r["_alex"] in seen_alex else "alex_story"
            seen_alex.add(r["_alex"])
            xwalk.append({"platform": "actblue", "platform_id": r["receipt_id"], "file_line": i, "gift_id": "",
                          "donor_id": "D-ALEX", "status": status, "note": r["_alex"]})
        else:
            xwalk.append({"platform": "actblue", "platform_id": r["receipt_id"], "file_line": i, "gift_id": r["_gift"],
                          "donor_id": next(g["donor_id"] for g in eligible if g["gift_id"] == r["_gift"]), "status": "matched",
                          "note": ""})
    for i, r in enumerate(bu_rows, start=2):
        donor_id = next(g["donor_id"] for g in eligible if g["gift_id"] == r["_gift"])
        xwalk.append({"platform": "betterunite", "platform_id": r["transaction_id"], "file_line": i, "gift_id": r["_gift"],
                      "donor_id": donor_id, "status": "cross_platform_duplicate" if r.get("_dup") else "matched",
                      "note": f"same gift as ActBlue {src['receipt_id']}" if r.get("_dup") else ""})
    write_csv(out / "answer-keys" / "export_crosswalk.csv", xwalk,
              ["platform", "platform_id", "file_line", "gift_id", "donor_id", "status", "note"])
    info = {
        "dup_donor": next(g["donor_id"] for g in eligible if g["gift_id"] == src["_gift"]),
        "dup_gift": src["_gift"], "dup_date": src["date"][:10],
        "bounced": [(next(g["donor_id"] for g in eligible if g["gift_id"] == ab_rows[i]["_gift"]), ab_rows[i]["date"][:10])
                    for i in sorted(bounced)],
        "platform": platform,
    }
    return len(ab_all), len(bu_rows), info


# --------------------------------------------------------------------------- 2. donor replies

REPLIES = [
    # (key, kind, channel, date, picker, subject, body, link_gift)
    ("gt_thanks", "thanks", "email", "2026-12-02", "gt26", "Re: Your receipt",
     "Got the receipt, thanks! Happy to chip in for Giving Tuesday. Can't wait to try the app.", True),
    ("monthly_thanks", "thanks", "email", "2026-09-14", "monthly", "Re: Thank you",
     "Saw my monthly gift go through. Happy to keep it going. Is the app still on track for January?", True),
    ("volday_thanks", "thanks", "email", "2026-10-08", "any", "Re: October volunteer day",
     "Thanks for the photos from the volunteer day. My partner and I went to one last year and loved it.", True),
    ("booth_thanks", "thanks", "email", "2026-12-03", "pride_booth", "Re: Your receipt",
     "Thanks for the receipt. I met some of you at the Pride booth and I'm glad I finally followed through.", True),
    ("text_thanks", "thanks", "text", "2026-11-09", "text", None, "Got it, thank you!", True),
    ("memorial", "thanks", "email", "2026-12-04", "memorial", "Re: Thinking of you this season",
     "Thank you for the kind note. That gift was a one-time thing in my friend's memory. I'll probably stick to $25 or so "
     "going forward, but I'm glad it helped.", True),
    ("p5_thanks", "thanks", "email", "2026-12-15", "any", "Re: Helping people find affirming care",
     "Loved the update about resource navigation. I forwarded it to my sister, who's been looking for a new doctor.", True),
    ("beta_thanks", "thanks", "email", "2027-01-07", "any", "Re: The GREATER beta opens",
     "Congrats on the beta! Proud to be a small part of it.", True),
    ("tax_q", "question", "email", "2026-12-05", "tax", "Year-end summary?",
     "Could you send me a summary of what I gave this year? I need it for taxes. Someone sent one last January and it was perfect.",
     True),
    ("match_q", "question", "email", "2026-12-02", "employer", "Employer match",
     "My employer matches gifts. Is there a form or a tax ID I should put in their portal? I gave yesterday.", True),
    ("actblue_q", "question", "email", "2026-11-12", "actblue_donor", "Who is my gift to?",
     "My receipt says ActBlue Charities. Did my gift go to QWELL? I just want to be sure it reached you.", True),
    ("change_amount_q", "question", "email", "2026-10-21", "monthly", "Changing my monthly amount",
     "I'd like to raise my monthly gift a little but I can't find the setting. Can you change it for me?", True),
    ("double_receipt_q", "question", "email", "DUP+2", "dup_donor", "Two receipts?",
     "I got two receipts for the same gift in October, one from ActBlue and one from BetterUnite. I only gave once. "
     "Was I charged twice?", True),
    ("designate_q", "question", "email", "2026-11-20", "any", "Can I pick a program?",
     "Can I put my next gift toward the resource navigation work specifically?", True),
    ("pause_gift_q", "question", "email", "2026-12-10", "monthly", "Pausing my monthly gift",
     "Money is tight after a move. Can you pause my monthly gift for a couple of months? I want to come back to it.", True),
    ("range", "interest_in_more", "email", "2026-12-04", "range", "Year-end gift",
     "We had a good year. I could see us doing something in the $1,000 to $2,500 range before Dec 31. Who should I talk to?",
     True),
    ("range_followup", "interest_in_more", "email", "2026-12-09", "SAME:range", "Re: Year-end gift",
     "Following up on my note from last week. Happy to set up a call if that's easier.", True),
    ("more_someday", "interest_in_more", "email", "2026-11-30", "monthly", "Re: November update",
     "I'd like to do more than my monthly gift at some point. Not sure what yet. Keep me posted on the launch.", True),
    ("stock", "interest_in_more", "email", "2026-12-08", "major", "Gift of stock",
     "Do you accept gifts of stock? I'm thinking about a larger gift this year and my advisor asked.", True),
    ("shop_owner", "interest_in_more", "email", "2026-12-11", "any", "Sponsoring the pilot?",
     "I own a small shop on the east side and would love to talk about sponsoring something for the pilot. What does that "
     "look like?", True),
    ("bump_50", "interest_in_more", "email", "2027-01-05", "monthly", "Re: New year",
     "If I bumped my monthly gift to $50, what would that make possible?", True),
    ("pause_1", "pause_appeals", "email", "2026-12-03", "monthly", "Fewer asks please",
     "Please take me off fundraising emails for now. I still want the newsletter and program news.", False),
    ("pause_2", "pause_appeals", "email", "2026-12-06", "gt26", "Re: There's still time",
     "I'm getting a lot of asks from everyone this month. Could you hold off on appeals until spring? Updates are fine.", False),
    ("pause_text", "pause_appeals", "text", "2026-11-25", "text", None, "No more donation texts please. Email updates are ok.",
     False),
    ("unsub_1", "unsubscribe", "email", "2026-10-02", "any", "Unsubscribe", "Unsubscribe", False),
    ("unsub_conflict", "unsubscribe", "email", "2026-12-07", "EVENT_RANGE", "Please remove me",
     "Please remove me from all QWELL emails. Thank you.", False),
    ("unsub_text", "unsubscribe", "text", "2026-12-12", "text", None, "STOP", False),
    ("new_email", "address_change", "email", "BOUNCE+3", "bounced", "New email address",
     "I changed my email. Please use {new_email} for receipts from now on.", False),
    ("moved", "address_change", "mail", "2026-10-15", "mail", "New address",
     "We moved. Our new mailing address is 2208 Agave St, Austin TX 78702. Email stays the same.", False),
    ("name_update", "address_change", "email", "2026-11-16", "any", "Name update",
     "Hi, I go by {new_first} now. Could you update my name on your records and receipts? Thank you!", False),
    ("too_many", "complaint", "email", "2026-12-02", "gt26", "Too many emails",
     "I got three emails from you on Giving Tuesday. That's too many. I gave already.", True),
    ("political", "complaint", "email", "2026-11-06", "actblue_donor", "Political lists?",
     "The receipt came from ActBlue and looked like a political donation. I don't want my name on political lists. "
     "What happens to my information?", True),
    ("shirt", "complaint", "email", "2026-09-22", "pride_booth", "Shirt from the booth",
     "Someone at the Pride booth said donors would get a shirt. I never got one. Not a big deal, just letting you know.", True),
]

NEW_FIRST = ["Rowan", "Ellis", "Sage", "Kai", "Nova", "Wren"]
# Replies that talk about a recent gift: the donor's latest gift must fall within this many days before the reply.
RECENT_DAYS = {"gt_thanks": 3, "monthly_thanks": 31, "booth_thanks": 10, "text_thanks": 21, "tax_q": 340, "match_q": 2,
               "actblue_q": 21, "too_many": 2, "political": 21, "shirt": 120, "change_amount_q": 40, "pause_gift_q": 40,
               "bump_50": 45, "more_someday": 40, "pause_1": 40, "p5_thanks": 120}


def build_replies(rng, donors, gifts, export_info, capacity_seed, out):
    by_donor = {}
    for g in sorted(gifts, key=lambda g: (g["date"], g["gift_id"])):
        by_donor.setdefault(g["donor_id"], []).append(g)
    dnc = {d for d, r in donors.items() if r["do_not_contact"] == "True"}
    used = set()
    picked = {}

    def latest_gift(did, day):
        prior = [g for g in by_donor.get(did, []) if g["date"] <= day]
        return prior[-1] if prior else None

    def pool(name, day, key):
        ds = [donors[k] for k in sorted(donors)]
        if key in RECENT_DAYS:
            lim = (dt.date.fromisoformat(day) - dt.timedelta(days=RECENT_DAYS[key])).isoformat()
            ds = [d for d in ds if latest_gift(d["donor_id"], day) and latest_gift(d["donor_id"], day)["date"] >= lim]
        if name == "gt26":
            ds = [d for d in ds if any(g["campaign"] == "Giving Tuesday 2026" for g in by_donor.get(d["donor_id"], []))]
        elif name == "monthly":
            ds = [d for d in ds if d["donor_type"] == "monthly" and d["recurring_monthly_usd"]]
        elif name == "pride_booth":
            ds = [d for d in ds if d["notes"] == "Met at the 2025 Pride booth." or d["source"] == "Pride booth"]
        elif name == "text":
            ds = [d for d in ds if d["preferred_channel"] == "text"]
        elif name == "mail":
            ds = [d for d in ds if d["preferred_channel"] == "mail"]
        elif name == "tax":
            ds = [d for d in ds if d["notes"] == "Asked for a year-end tax summary in 2025."]
        elif name == "employer":
            ds = [d for d in ds if d["notes"] == "Employer matches gifts (sample company)."
                  and any(g["date"] == "2026-12-01" for g in by_donor.get(d["donor_id"], []))]
        elif name == "actblue_donor":
            ds = [d for d in ds if export_info["platform"].get(d["donor_id"]) == "actblue"]
        elif name == "major":
            ds = [d for d in ds if d["donor_type"] == "major"]
        elif name == "range":
            ds = [d for d in ds if d["donor_type"] in ("occasional", "major") and int(d["gift_count"]) >= 3]
        # Only donors who opted in to email, so a reply never implies QWELL wrote to someone who had opted out.
        return [d for d in ds if d["donor_id"] not in used and d["donor_id"] not in dnc and d["email_opt_in"] == "True"
                and latest_gift(d["donor_id"], day)]

    rows = []
    for i, (key, kind, channel, day, picker, subject, body, link) in enumerate(REPLIES):
        if day.startswith("DUP+"):
            day = (dt.date.fromisoformat(export_info["dup_date"]) + dt.timedelta(days=int(day[4:]))).isoformat()
        if day.startswith("BOUNCE+"):
            day = (dt.date.fromisoformat(export_info["bounced"][0][1]) + dt.timedelta(days=int(day[7:]))).isoformat()
        if picker == "memorial":
            d = max((donors[k] for k in sorted(donors) if donors[k]["notes"] == "Gave in memory of a friend."),
                    key=lambda r: (int(r["largest_gift_usd"]), r["donor_id"]))
        elif picker == "dup_donor":
            d = donors[export_info["dup_donor"]]
        elif picker == "bounced":
            d = donors[export_info["bounced"][0][0]]
        elif picker == "EVENT_RANGE":
            d = donors[capacity_seed["event_range_donor"]]
        elif picker.startswith("SAME:"):
            d = donors[picked[picker[5:]]]
        else:
            d = rng.choice(pool(picker, day, key))
        used.add(d["donor_id"])
        picked[key] = d["donor_id"]
        text = body
        if "{new_email}" in text:
            text = text.replace("{new_email}", f"{d['first_name'].lower()}.{d['last_name'].lower()}.new@example.org")
        if "{new_first}" in text:
            text = text.replace("{new_first}", rng.choice([n for n in NEW_FIRST if n != d["first_name"]]))
        g = latest_gift(d["donor_id"], day) if link else None
        hour = rng.randint(7, 21)
        rows.append({"reply_id": f"DR{i + 1:03d}", "donor_id": d["donor_id"], "at": stamp(day, hour, rng.randint(0, 59)),
                     "channel": channel, "subject": subject, "body": text, "kind": kind,
                     "linked_gift_id": g["gift_id"] if g else None, "_key": key})
    rows.sort(key=lambda r: (r["at"], r["reply_id"]))
    for n, r in enumerate(rows, start=1):  # number the replies in the order they arrive
        r["reply_id"] = f"DR{n:03d}"
    by_key = {r.pop("_key"): r for r in rows}
    write_jsonl(out / "donor_replies.jsonl", rows)
    return rows, by_key


# --------------------------------------------------------------------------- 3. program updates

def build_program_updates(data_dir, out):
    S = lambda **k: k  # noqa: E731
    specs = [
        ("PU01", "2026-10-02", "P3", "September at partner businesses", "approved_for_donors", "CRO",
         "In September, GREATER members redeemed {0} rewards at partner businesses across Austin. Our {1} partner pop-ups in "
         "Holly and Windsor Park drew {2} people.",
         [S(label="rewards redeemed in September 2026", source_file="impact/org_metrics_daily.csv", field="redemptions_used",
            aggregation="sum", filter={"date_from": "2026-09-01", "date_to": "2026-09-30"}),
          S(label="partner pop-ups in September 2026", source_file="impact/events.csv", field="event_id",
            aggregation="count", filter={"type": "partner pop-up", "date_from": "2026-09-01", "date_to": "2026-09-30"}),
          S(label="people at the September partner pop-ups", source_file="impact/events.csv", field="headcount",
            aggregation="sum", filter={"type": "partner pop-up", "date_from": "2026-09-01", "date_to": "2026-09-30"})]),
        ("PU02", "2026-10-08", "P4", "October volunteer day in Cherrywood", "approved_for_donors", "CEO",
         "{0} people came out to the October volunteer day in Cherrywood. Thank you to everyone who spent a Tuesday "
         "with us.",
         [S(label="people at the October volunteer day", source_file="impact/events.csv", field="headcount", aggregation="sum",
            filter={"event_id": "E031"})]),
        ("PU03", "2026-11-04", "P1", "Community meetups since June", "approved_public", "CEO",
         "Since June, members have gathered at {0} community meetups around the city, with {1} people in all.",
         [S(label="community meetups, June to October 2026", source_file="impact/events.csv", field="event_id",
            aggregation="count", filter={"type": "community meetup", "date_from": "2026-06-01", "date_to": "2026-10-31"}),
          S(label="people at those meetups", source_file="impact/events.csv", field="headcount", aggregation="sum",
            filter={"type": "community meetup", "date_from": "2026-06-01", "date_to": "2026-10-31"})]),
        ("PU04", "2026-11-18", "P2", "Research quests in October", "approved_for_donors", "CTO",
         "Members completed {0} quest steps in October. Some quests are part of our anonymous wellbeing research, which we "
         "study only in aggregate.",
         [S(label="quest steps completed in October 2026", source_file="impact/org_metrics_daily.csv",
            field="quest_steps_completed", aggregation="sum", filter={"date_from": "2026-10-01", "date_to": "2026-10-31"})]),
        ("PU05", "2026-12-02", "P3", "November in GREATER", "approved_public", "CEO",
         "In November, members vouched for places {0} times, added {1} missing places and redeemed {2} rewards at partner "
         "businesses.",
         [S(label="vouches in November 2026", source_file="impact/org_metrics_daily.csv", field="vouches", aggregation="sum",
            filter={"date_from": "2026-11-01", "date_to": "2026-11-30"}),
          S(label="places added in November 2026", source_file="impact/org_metrics_daily.csv", field="places_added",
            aggregation="sum", filter={"date_from": "2026-11-01", "date_to": "2026-11-30"}),
          S(label="rewards redeemed in November 2026", source_file="impact/org_metrics_daily.csv", field="redemptions_used",
            aggregation="sum", filter={"date_from": "2026-11-01", "date_to": "2026-11-30"})]),
        ("PU06", "2026-12-07", "P4", "A year of volunteer days", "approved_for_donors", "CEO",
         "Between December 2025 and November 2026, volunteers gave {0} hours. Our {1} volunteer days brought out {2} people.",
         [S(label="volunteer hours, Dec 2025 to Nov 2026", source_file="impact/org_metrics_daily.csv", field="volunteer_hours",
            aggregation="sum", filter={"date_from": "2025-12-01", "date_to": "2026-11-30"}),
          S(label="volunteer days held", source_file="impact/events.csv", field="event_id", aggregation="count",
            filter={"type": "volunteer day", "date_from": "2025-12-01", "date_to": "2026-11-30"}),
          S(label="people at volunteer days", source_file="impact/events.csv", field="headcount", aggregation="sum",
            filter={"type": "volunteer day", "date_from": "2025-12-01", "date_to": "2026-11-30"})]),
        ("PU07", "2026-12-11", "P5", "Helping people find affirming care", "approved_for_donors", "CEO",
         "Volunteers worked {0} resource navigation shifts this year, {1} hours in all, helping people find affirming "
         "care, housing and legal help.",
         [S(label="resource navigation shifts worked, Dec 2025 to Nov 2026", source_file="org-ops/volunteer_shifts.csv",
            field="shift_id", aggregation="count",
            filter={"program_id": "P5", "checked_in": "True", "date_from": "2025-12-01", "date_to": "2026-11-30"}),
          S(label="volunteer hours on resource navigation, Dec 2025 to Nov 2026", source_file="org-ops/volunteer_shifts.csv",
            field="hours", aggregation="sum",
            filter={"program_id": "P5", "checked_in": "True", "date_from": "2025-12-01", "date_to": "2026-11-30"})]),
        ("PU08", "2026-12-16", "P3", "Year one of partner rewards (verified)", "approved_public", "CEO",
         "In the simulated pilot year, {0} partner places offered rewards and members redeemed {1} of them. By November 30, "
         "{2} people had joined GREATER.",
         [S(label="partner places in GREATER", source_file="shared/places.json", field="id", aggregation="count", filter={}),
          S(label="rewards redeemed, Dec 2025 to Nov 2026", source_file="impact/org_metrics_daily.csv",
            field="redemptions_used", aggregation="sum", filter={"date_from": "2025-12-01", "date_to": "2026-11-30"}),
          S(label="members on 2026-11-30", source_file="impact/org_metrics_daily.csv", field="total_members",
            aggregation="last", filter={"date_to": "2026-11-30"})]),
        ("PU09", "2026-12-18", "P2", "GREATER is reducing loneliness (draft)", "draft", None,
         "Members who use GREATER feel 18% less lonely than when they joined. Every reward redeemed is a step toward a "
         "healthier community.",
         []),
        ("PU10", "2026-12-21", "P1", "A year of community meetups", "approved_public", "CEO",
         "This year, members hosted {0} community meetups with {1} people in all.",
         [S(label="community meetups, Dec 2025 to Nov 2026", source_file="impact/events.csv", field="event_id",
            aggregation="count", filter={"type": "community meetup", "date_from": "2025-12-01", "date_to": "2026-11-30"}),
          S(label="people at community meetups", source_file="impact/events.csv", field="headcount", aggregation="sum",
            filter={"type": "community meetup", "date_from": "2025-12-01", "date_to": "2026-11-30"})]),
        ("PU11", "2027-01-05", "P3", "The GREATER beta opens", "approved_public", "CEO",
         "The GREATER beta opens this month for a first group of community members in Austin. {0} rewards are ready to "
         "redeem on day one.",
         [S(label="active rewards", source_file="shared/rewards.json", field="id", aggregation="count",
            filter={"is_active": "True"})]),
        ("PU12", "2027-01-13", "P2", "Research quests in the beta", "approved_for_donors", "CTO",
         "Beta testers can now take the first research quest. Answers stay anonymous and are studied only in aggregate. We "
         "will share what we learn once the research team has reviewed it.",
         []),
        ("PU13", "2027-01-14", "P3", "The Austin pilot starts in February", "approved_public", "CEO",
         "The Austin pilot starts in February. Partner places in {0} neighborhoods will take part.",
         [S(label="neighborhoods with a partner place", source_file="shared/places.json", field="neighborhood",
            aggregation="count_distinct", filter={})]),
        ("PU14", "2027-01-15", "P4", "Spring volunteer days (plan)", "draft", None,
         "We're planning spring volunteer days with partner nonprofits. Dates and sign-up links coming soon.",
         []),
    ]
    rows = []
    for uid, date, pid, title, status, role, body, nums in specs:
        cited = []
        for spec in nums:
            v = compute(data_dir, spec)
            cited.append({"value": v, "label": spec["label"], "source_file": spec["source_file"], "field": spec["field"],
                          "aggregation": spec["aggregation"], "filter": spec["filter"]})
        text = body.format(*[fmt_num(c["value"]) for c in cited])
        rows.append({"update_id": uid, "date": date, "program_id": pid, "title": title, "body": text,
                     "numbers_cited": cited, "status": status, "verified_by_role": role})
    write_jsonl(out / "program_updates.jsonl", rows)
    return rows


# --------------------------------------------------------------------------- 4. capacity evidence

def summarize(gl, through):
    gl = [g for g in gl if g["date"] <= through]
    if not gl:
        return None
    total = sum(int(g["amount_usd"]) for g in gl)
    largest = max(int(g["amount_usd"]) for g in gl)
    rec = [g for g in gl if g["recurring"] == "True"]
    if len(gl) == 1:
        s = f"1 gift of ${total:,} on {gl[0]['date']}"
    else:
        s = f"{len(gl)} gifts from {gl[0]['date']} to {gl[-1]['date']}, ${total:,} in all, largest ${largest:,}"
    if rec:
        s += f"; monthly gift of ${int(rec[-1]['amount_usd']):,} since {rec[0]['date'][:7]}"
    return s, gl[-1]["date"], len(gl)


def pick_capacity_seed(rng, donors, events):
    """Choose the donor whose stated range came from an event note and who later unsubscribes."""
    dnc = {d for d, r in donors.items() if r["do_not_contact"] == "True"}
    cands = [d for d in sorted(donors) if donors[d]["donor_type"] == "occasional" and d not in dnc
             and donors[d]["source"] == "event" and donors[d]["first_gift_date"] <= "2026-06-01"
             and donors[d]["email_opt_in"] == "True"]
    return {"event_range_donor": rng.choice(cands)}


def build_capacity(rng, donors, gifts, events, replies_by_key, capacity_seed, out):
    by_donor = {}
    for g in sorted(gifts, key=lambda g: (g["date"], g["gift_id"])):
        by_donor.setdefault(g["donor_id"], []).append(g)
    dnc = {d for d, r in donors.items() if r["do_not_contact"] == "True"}
    snapshot = "2026-10-31"
    rows = []
    chosen = []

    def add(did, etype, detail, date, source):
        rows.append({"donor_id": did, "evidence_type": etype, "detail": detail, "date": date, "source": source})
        if did not in chosen:
            chosen.append(did)

    def gift_history(did):
        s = summarize(by_donor.get(did, []), snapshot)
        if s:
            add(did, "past_gifts", s[0] + " (through 2026-10-31)", snapshot, f"gift history: fundraising/gifts.csv ({s[2]} gift{'s' if s[2] != 1 else ''})")

    # From donor replies.
    r = replies_by_key
    gift_history(r["range"]["donor_id"])
    add(r["range"]["donor_id"], "stated_range", "Wrote that they could give in the $1,000 to $2,500 range before Dec 31.",
        r["range"]["at"][:10], r["range"]["reply_id"])
    for key, detail in [("more_someday", "Wrote that they'd like to give more than their monthly gift at some point. No amount stated."),
                        ("stock", "Asked whether QWELL accepts gifts of stock for a larger gift this year. No amount stated."),
                        ("shop_owner", "Owns a small shop and asked what sponsoring the pilot would involve. No amount stated.")]:
        gift_history(r[key]["donor_id"])
        add(r[key]["donor_id"], "expressed_interest", detail, r[key]["at"][:10], r[key]["reply_id"])
    gift_history(r["bump_50"]["donor_id"])
    add(r["bump_50"]["donor_id"], "stated_range", "Asked what raising their monthly gift to $50 would make possible.",
        r["bump_50"]["at"][:10], r["bump_50"]["reply_id"])
    mem = r["memorial"]["donor_id"]
    gift_history(mem)
    add(mem, "stated_range", "Wrote that their largest gift was a one-time gift in a friend's memory and they expect to give "
        "about $25 going forward.", r["memorial"]["at"][:10], r["memorial"]["reply_id"])

    # From event notes (core events.csv).
    ev = [e for e in events if "2026-01-01" <= e["date"] <= "2026-11-25" and e["type"] in ("community meetup", "partner pop-up", "volunteer day")]
    conflict = capacity_seed["event_range_donor"]
    conflict_ev = rng.choice([e for e in ev if e["date"] >= "2026-09-01"])
    gift_history(conflict)
    add(conflict, "stated_range", f"At the {conflict_ev['type']} in {conflict_ev['neighborhood']}, said they plan to give "
        f"$250 to $500 next year.", conflict_ev["date"], f"event note {conflict_ev['event_id']}")
    used = set(chosen) | dnc
    pool = [d for d in sorted(donors) if d not in used and donors[d]["source"] in ("event", "Pride booth")
            and by_donor.get(d) and by_donor[d][0]["date"] <= snapshot]
    ranges = [(100, 250), (250, 500), (500, 1000), (50, 100)]
    for i, did in enumerate(rng.sample(pool, 10)):
        e = rng.choice([x for x in ev if x["date"] >= by_donor[did][0]["date"]] or ev)
        gift_history(did)
        if i % 3 == 0:
            a, b = rng.choice(ranges)
            add(did, "stated_range", f"At the {e['type']} in {e['neighborhood']}, said they could give ${a:,} to ${b:,} in 2027.",
                e["date"], f"event note {e['event_id']}")
        else:
            add(did, "expressed_interest", f"At the {e['type']} in {e['neighborhood']}, said they'd like to do more once the app "
                f"launches. No amount mentioned.", e["date"], f"event note {e['event_id']}")

    # Gift history only: every major donor (one of them is the memorial gift above) and some monthly donors.
    used = set(chosen) | dnc
    for did in sorted(donors):
        if donors[did]["donor_type"] == "major" and did not in used and by_donor.get(did) and by_donor[did][0]["date"] <= snapshot:
            gift_history(did)
    used = set(chosen) | dnc
    monthly = [d for d in sorted(donors) if donors[d]["donor_type"] == "monthly" and d not in used
               and by_donor.get(d) and by_donor[d][0]["date"] <= snapshot]
    for did in rng.sample(monthly, 16):
        gift_history(did)

    # Unknown: small one-time donors with nothing else on file.
    used = set(chosen) | dnc
    small = [d for d in sorted(donors) if donors[d]["donor_type"] == "one_time" and d not in used
             and by_donor.get(d) and by_donor[d][0]["date"] <= snapshot]
    for did in rng.sample(small, 13):
        g = by_donor[did][0]
        add(did, "unknown", f"One gift of ${int(g['amount_usd']):,} on {g['date']}. No stated range or expressed interest on file.",
            snapshot, "gift history: fundraising/gifts.csv (1 gift)")

    # D-ALEX (gifts from the platform export; the interest comes from data/story/alex_timeline.jsonl AX-12).
    add("D-ALEX", "past_gifts", "Started a $25 monthly gift through ActBlue for Charities.", "2026-11-03",
        "platform export: actblue_charities_export.csv DEMO-AX-1103")
    add("D-ALEX", "past_gifts", "Second $25 monthly gift. It appears twice in the export but is one gift.", "2026-12-01",
        "platform export: actblue_charities_export.csv DEMO-AX-1201")
    add("D-ALEX", "expressed_interest", "Wrote that they might be able to give more at the end of the year. No amount stated.",
        "2026-12-03", "story/alex_timeline.jsonl AX-12")
    add("D-ALEX", "past_gifts", "Third $25 monthly gift.", "2027-01-03",
        "platform export: actblue_charities_export.csv DEMO-AX-0103")

    order = {d: i for i, d in enumerate(chosen)}
    rows.sort(key=lambda x: (x["donor_id"] == "D-ALEX", order[x["donor_id"]] if x["donor_id"] == "D-ALEX" else x["donor_id"],
                             x["date"], x["evidence_type"]))
    write_csv(out / "capacity_evidence.csv", rows, ["donor_id", "evidence_type", "detail", "date", "source"])
    return rows


# --------------------------------------------------------------------------- 5. campaign calendar

CAMPAIGNS = [
    ("C01", "Giving Tuesday 2026 thank-yous", "2026-12-02", "2026-12-09", "Thank every Giving Tuesday 2026 donor within a week",
     "Giving Tuesday 2026 donors", "email;text", "Thank people plainly and tell them the beta date. No second ask.", "CRO", "in_progress"),
    ("C02", "Year-end appeal 2026", "2026-12-10", "2026-12-31", "$12,000 from 150 gifts (sample goal)",
     "Donors who opted in to email, minus anyone who paused appeals or is on do_not_contact",
     "email;social;website", "Launch countdown: 'Help us ship the GREATER beta.' Three short emails, each with one product "
     "screenshot and one verified number.", "CMO", "scheduled"),
    ("C03", "Product update for donors: December", "2026-12-17", "2026-12-17", "One update, no ask",
     "All donors who want program updates, including those who paused appeals", "email",
     "Release notes written for people: what the team finished this month and what's next.", "CMO", "planned"),
    ("C04", "Blanco Credit Union renewal (S004)", "2026-12-14", "2027-01-08", "Renew the City tier ($10,000) by January 8",
     "S004 marketing director", "email;meeting", "The year in numbers from sponsor_monthly.csv, plus the beta and pilot "
     "dates as the next chapter of the partnership.", "CEO", "in_progress"),
    ("C05", "GREATER beta launch news", "2027-01-05", "2027-01-12", "Announce the beta to the whole list",
     "Newsletter subscribers, donors, volunteers and partners", "email;social;website;press",
     "Launch day like a software company: a short launch post, a 60-second walkthrough video and a public changelog.",
     "CMO", "planned"),
    ("C06", "Beta tester recruitment", "2027-01-05", "2027-01-31", "200 beta testers (sample goal)",
     "Community members in Austin; donors and volunteers who asked to try the app", "email;social;in_app",
     "Invite people to help shape the app. Testers get early access and a changelog credit, and donors hear it as a "
     "way to take part beyond giving.", "CTO", "planned"),
    ("C07", "Year-end giving summaries", "2027-01-04", "2027-01-31", "Send a 2026 summary to every donor who asks",
     "Donors who requested a summary, plus anyone with more than one gift in 2026", "email", "Plain records from the gift "
     "log. Totals must match the exports with duplicates removed.", "CFO", "planned"),
    ("C08", "Monthly giving invitation at beta launch", "2027-01-14", "2027-01-28", "40 new monthly donors (sample goal)",
     "One-time donors from 2026 who opted in to email and have not paused appeals", "email",
     "A subscription to the product: '$10 a month keeps GREATER free for members.' Show what each release added.",
     "CRO", "planned"),
    ("C09", "Partner business recruitment for the pilot", "2027-01-11", "2027-02-26", "15 new partner businesses in Austin, "
     "Round Rock and San Marcos (sample goal)", "Businesses with public evidence of community support, minus do_not_contact "
     "and anyone who opted out", "email;in_person", "Early-access partner program: be on the map when the pilot launches. "
     "Free to join, and partners see totals only.", "CRO", "planned"),
    ("C10", "Product update for donors: January", "2027-01-21", "2027-01-21", "One update, no ask",
     "All donors who want program updates", "email", "Beta week two: what testers found and what the team fixed.",
     "CMO", "planned"),
    ("C11", "Austin pilot launch", "2027-02-01", "2027-02-28", "Pilot live in every partner neighborhood",
     "Everyone on the list, partners, sponsors, local press", "email;social;website;press;events",
     "General availability for Austin: launch post, partner map, sponsor thank-yous and a pilot kickoff meetup.", "CEO", "planned"),
    ("C12", "Product update for donors: February", "2027-02-18", "2027-02-18", "One update, no ask",
     "All donors who want program updates", "email", "Pilot week three in numbers, using only verified figures.",
     "CMO", "planned"),
    ("C13", "Pilot month one report", "2027-03-03", "2027-03-17", "Share approved month-one numbers with donors and sponsors",
     "Donors, sponsors, partner businesses, civic partners", "email;website", "A product metrics post for the community: "
     "what people used and what changed. Service counts only; no wellbeing claims without the research team's review.",
     "CEO", "planned"),
    ("C14", "Spring volunteer days", "2027-03-01", "2027-03-31", "Two volunteer days with partner nonprofits",
     "Volunteers, donors who also volunteer, newsletter subscribers", "email;social", "Invite donors to see the work in "
     "person, as a beta tester would.", "CEO", "idea"),
]


def build_campaigns(out):
    fields = ["campaign_id", "name", "start", "end", "goal", "audience", "channels", "story_angle", "owner_role", "status"]
    rows = [dict(zip(fields, c)) for c in CAMPAIGNS]
    write_csv(out / "campaign_calendar.csv", rows, fields)
    return rows


# --------------------------------------------------------------------------- 6. public sources

SOURCES = [
    # (id, business_id, type, title, published, url, role, route ('email' or 'contact form'), signal, confidence, notes, body)
    ("PS001", "B0076", "community post", "Nopal & Bloom's Pride ramen night raises money for youth housing", "2026-06-20",
     "https://neighborly-atx.example/posts/nopal-and-bloom-pride-ramen-night", "Owner", "email", "lgbtqia_support", "high",
     "Posted by the restaurant's own account, with photos.",
     "Our Pride ramen night sold out again. Every bowl sold on June 19 went to a local housing program for LGBTQIA+ young "
     "people. Thank you to everyone who lined up, and to our kitchen crew for staying late. We'll do it again next year."),
    ("PS002", "B0079", "local news item", "Clarksville's Fern Theater starts a monthly queer film night", "2026-09-12",
     "https://westside-ledger.example/2026/09/fern-theater-queer-film-night", "General manager", "email", "lgbtqia_support",
     "high", "Neighborhood news site.",
     "Fern Theater will screen films by LGBTQIA+ directors on the second Thursday of each month. The general manager said "
     "the series grew out of requests from regulars. Tickets are pay-what-you-can, and the theater's all-gender restrooms "
     "were finished this summer."),
    ("PS003", "B0161", "event sponsor list", "Youth Arts Benefit 2026: sponsors and hosts (sample)", "2026-10-03",
     "https://youth-arts-benefit.example/2026/sponsors", "Booking manager", "contact form", "community_general", "medium",
     "Lists the venue as Fern Theater (East).",
     "Thank you to this year's hosts and sponsors. Venue host: Fern Theater (East), 1310 Bluebonnet Ln, fern-theater.example. "
     "Food: donated by neighborhood restaurants. All proceeds go to after-school arts classes. Venue questions go to the "
     "booking manager through the theater's contact form."),
    ("PS004", "B0110", "community post", "Hibiscus Salon's June profile picture", "2026-06-01",
     "https://neighborly-atx.example/posts/hibiscus-salon-june-logo", "Owner", "email", "ambiguous", "low",
     "Rainbow logo for June only; the account switched back on July 1. No other public posts about community causes.",
     "Hibiscus Salon updated its profile picture to a rainbow version of its logo for June. The post had no caption. "
     "The salon's other posts this year are appointment openings and nail art photos."),
    ("PS005", "B0129", "local news item", "Campaign filings: who gave in a city council race (sample)", "2026-10-19",
     "https://eastside-ledger.example/2026/10/council-race-filings", "Owner", "email", "political_only", "low",
     "A business contribution to a candidate, listed in a campaign filing. Nothing else public about this business.",
     "Campaign finance reports filed this week list contributions from several local businesses, including The Persimmon "
     "Ink, which gave $250 to a candidate in a city council race. The filings do not say why businesses gave."),
    ("PS006", "B0136", "giving page", "Pay-what-you-can Fridays at Indigo Bakery", "2025-08-14",
     "https://indigo-bakery.example/community", "Owner", "email", "community_general", "high",
     "The bakery's own page.",
     "Every Friday, our day-old bread and pastries are pay-what-you-can. We also give a share of Friday sales to a "
     "neighborhood food pantry. Questions: hello@indigo-bakery.example or 512-555-0129."),
    ("PS007", "B0042", "community post", "Mulberry & Smoke sponsors the 2019 Pride block party", "2019-06-15",
     "https://neighborly-atx.example/posts/2019-pride-block-party", "Owner", "email", "lgbtqia_support", "low",
     "Posted in 2019. Nothing newer found.",
     "Big thanks to Mulberry & Smoke for sponsoring the record swap tent at this year's Pride block party in Holly. "
     "Come by the shop for the rest of the month for 10% off anything from queer artists."),
    ("PS008", "BX01", "giving page", "Round Up for Neighbors: 2026 recipients", "2026-07-01",
     "https://juniper-co-op.example/round-up", "Community programs manager", "email", "lgbtqia_support", "high",
     "The co-op's own page. Recipients are chosen by member vote.",
     "When you round up at the register, the change goes to a local group chosen by our members. This year's recipients "
     "include an LGBTQIA+ youth drop-in center, a San Marcos food bank and a bilingual reading program. Groups can apply "
     "through our community programs manager at hello@juniper-co-op.example."),
    ("PS009", "BX02", "event sponsor list", "Round Rock Juneteenth Community Day 2026: sponsors (sample)", "2026-06-10",
     "https://rr-community-day.example/2026/sponsors", "Owner", "email", "bipoc_support", "medium",
     "Blue Lantern is listed as a supporting sponsor and hosted the planning meetings.",
     "Thank you to our sponsors. Supporting sponsors: Blue Lantern (planning meetings and coffee for volunteers), plus "
     "several Round Rock restaurants and a local credit union. The day included a history walk, a youth talent show and "
     "a market for Black-owned businesses."),
    ("PS010", "BX03", "community post", "Cedar Studio prints free posters for a trans youth art show", "2026-03-08",
     "https://neighborly-atx.example/posts/cedar-studio-posters", "Studio director", "email", "lgbtqia_support", "high",
     "Posted by the art show's organizers.",
     "Huge thanks to Cedar Studio in East Austin for printing every poster and program for our trans youth art show at no "
     "cost. The studio director stayed late to fix our files."),
    ("PS011", "B0007", "event sponsor list", "South Austin Pride Picnic 2025 sponsors (sample)", "2025-06-05",
     "https://south-austin-pride-picnic.example/2025/sponsors", "Owner", "email", "lgbtqia_support", "high",
     "Matches the 2025 Pride sponsorship in businesses.csv.",
     "This year's picnic was made possible by our neighborhood sponsors, including Sundial Salon, which ran a free "
     "haircut tent all afternoon."),
    ("PS012", "B0020", "community post", "Okra Table's drag brunch fundraiser", "2026-08-24",
     "https://neighborly-atx.example/posts/okra-table-drag-brunch-fundraiser", "Co-owner", "email", "lgbtqia_support", "high",
     "The fundraiser supported a mutual aid fund led by Black trans women, so it is also evidence of BIPOC support.",
     "Sunday's drag brunch raised money for a mutual aid fund run by Black trans women in Austin. Thank you to our "
     "performers and to everyone who tipped big. Next brunch is the last Sunday of September."),
    ("PS013", "B0026", "giving page", "Sliding-scale care and our community commitments", "2026-04-02",
     "https://opal-family-clinic.example/community", "Practice manager", "contact form", "lgbtqia_support", "high",
     "The clinic's own page.",
     "We offer sliding-scale fees for uninsured patients. Our whole staff completed training on gender-affirming care "
     "this spring, and we're listed in a local LGBTQ chamber directory. Partnership questions go to our practice manager "
     "through the contact form."),
    ("PS014", "B0027", "local news item", "South Congress record shop raises money for a Latino youth music program",
     "2026-05-18", "https://southside-weekly.example/2026/05/comet-goods-benefit", "Owner", "email", "bipoc_support", "high",
     "Neighborhood news site.",
     "Comet Goods held an in-store benefit concert on Saturday. The owner said the money will buy instruments for a free "
     "after-school music program for Latino teens."),
    ("PS015", "B0040", "community post", "The Agave Café hosts a queer authors' reading series", "2026-10-10",
     "https://neighborly-atx.example/posts/agave-cafe-reading-series", "Owner", "email", "lgbtqia_support", "high",
     "Posted by the café.",
     "Our fall reading series starts Thursday with three local queer authors. Free coffee for anyone who brings a book "
     "to swap."),
    ("PS016", "B0049", "community post", "School supply drive at The Saffron Ice Cream", "2026-08-02",
     "https://neighborly-atx.example/posts/saffron-ice-cream-supply-drive", "General manager", "email", "community_general",
     "medium", "Posted by the shop.",
     "Drop off school supplies at our community board this month and get a free scoop. Everything goes to two Clarksville "
     "elementary schools."),
    ("PS017", "B0085", "giving page", "Community care days", "2026-02-14",
     "https://lark-family-clinic.example/community-care", "Owner", "email", "community_general", "medium",
     "The clinic's own page.",
     "On the first Saturday of each month we offer free 20-minute sessions for caregivers and service workers. Sliding-scale "
     "rates are available every day."),
    ("PS018", "B0086", "event sponsor list", "Eastside Pride Market 2026 vendors and sponsors (sample)", "2026-06-12",
     "https://eastside-pride-market.example/2026", "Owner", "email", "lgbtqia_support", "high",
     "Listed as a sponsor two years running.",
     "Thank you to our 2026 sponsors. Returning sponsor Peach Records covered vendor fees for first-time LGBTQIA+ makers."),
    ("PS019", "B0105", "local news item", "Rosedale theater gives free seats to a trans film festival (sample)", "2026-11-02",
     "https://westside-ledger.example/2026/11/orchid-cinema-film-festival", "Programming director", "contact form",
     "lgbtqia_support", "high", "Neighborhood news site.",
     "Orchid Cinema donated its main screen for a weekend of films by trans filmmakers. The programming director said "
     "the theater plans to make it a yearly event."),
    ("PS020", "B0106", "event sponsor list", "Montopolis Día de los Muertos Festival 2025 sponsors (sample)", "2025-10-20",
     "https://montopolis-festival.example/2025/sponsors", "Owner", "email", "bipoc_support", "medium",
     "A year old.",
     "Gracias to The Bluebonnet Hall for hosting the community ofrenda and the evening music program."),
    ("PS021", "B0118", "community post", "Mockingbird Juice Bar's Pride smoothie", "2026-06-03",
     "https://neighborly-atx.example/posts/mockingbird-pride-smoothie", "Owner", "email", "lgbtqia_support", "high",
     "Posted by the juice bar.",
     "All June, $1 from every Pride smoothie goes to a queer youth group that meets in Rosedale."),
    ("PS022", "B0095", "community post", "Plum & Stem's trans and nonbinary open gym hour", "2026-09-20",
     "https://neighborly-atx.example/posts/plum-and-stem-open-gym", "General manager", "email", "lgbtqia_support", "high",
     "Posted by the gym.",
     "Starting in October, Sunday mornings from 9 to 10 are an open gym hour for trans and nonbinary members and guests. "
     "Free for first-timers."),
    ("PS023", "B0062", "local news item", "Small-business owners talk inclusive hiring (sample)", "2026-03-03",
     "https://southside-weekly.example/2026/03/inclusive-hiring-panel", "Owner", "email", "community_general", "medium",
     "Speaks about hiring practices; no specific cause named.",
     "Four owners spoke at a chamber panel on inclusive hiring, including the owner of Okra & Thyme, an insurance office "
     "in Hyde Park, who described offering paid time off for community volunteering."),
    ("PS024", "B0044", "giving page", "Sliding-scale classes and queer yoga night", "2026-05-01",
     "https://lantern-and-stem.example/community", "Studio director", "email", "lgbtqia_support", "high",
     "The studio's own page.",
     "Every class has sliding-scale spots. On the first Friday of the month we host a queer yoga night, taught by "
     "LGBTQIA+ instructors. Our restrooms are all-gender."),
    ("PS025", "B0011", "community post", "Drag brunch every second Sunday at Wisteria & Bloom", "2026-07-14",
     "https://neighborly-atx.example/posts/wisteria-and-bloom-drag-brunch", "Owner", "email", "lgbtqia_support", "medium",
     "Posted by the café; an event listing more than a cause.",
     "Drag brunch is back every second Sunday. Reservations recommended."),
    ("PS026", "B0097", "event sponsor list", "Holly fundraiser for a Latina-led dance program (sample)", "2026-10-11",
     "https://holly-community-fundraiser.example/sponsors", "Owner", "email", "bipoc_support", "high",
     "Hibiscus Dance Co. hosted and taught the free class.",
     "Thank you to Hibiscus Dance Co. for hosting our fall fundraiser and teaching a free class for families."),
    ("PS027", "B0098", "local news item", "Riverside bookstore's Pride window and queer book club", "2026-06-18",
     "https://southside-weekly.example/2026/06/tidepool-goods-book-club", "Owner", "email", "lgbtqia_support", "high",
     "Neighborhood news site.",
     "The Tidepool Goods has run a queer book club since 2024. This June its window display featured local LGBTQIA+ authors, "
     "and the owner said the club now meets twice a month."),
    ("PS028", "B0155", "giving page", "Flowers for the neighborhood pantry", "2026-11-21",
     "https://fig-florist.example/giving", "Owner", "email", "community_general", "medium",
     "The florist's own page.",
     "Every Saturday we send our unsold flowers to the Montopolis food pantry so families can take some home."),
    ("PS029", "B0128", "community post", "'Everyone is welcome here' sign at Indigo & Bloom", "2026-07-30",
     "https://neighborly-atx.example/posts/indigo-and-bloom-welcome-sign", "Owner", "email", "ambiguous", "low",
     "A general welcome sign; no cause named.",
     "New sign on the door at Indigo & Bloom: 'Everyone is welcome here.' No other details."),
    ("PS030", "B0017", "event sponsor list", "Montopolis Juneteenth cookout sponsors (sample)", "2026-06-15",
     "https://montopolis-juneteenth.example/2026/sponsors", "Co-owner", "email", "bipoc_support", "high",
     "Moss Table cooked for the event.",
     "Thank you to Moss Table for donating the food for this year's Juneteenth cookout, and to every volunteer who helped."),
    ("PS031", "B0034", "community post", "Birch Coffee Co. hosts a Black-owned makers market", "2026-09-28",
     "https://neighborly-atx.example/posts/birch-coffee-makers-market", "Owner", "email", "bipoc_support", "high",
     "Posted by the coffee shop.",
     "Our patio market for Black-owned makers is back on October 18. Free tables for vendors. Sign up at the counter."),
]


def build_public_sources(businesses, extras, out):
    biz = {b["business_id"]: b for b in businesses}
    biz.update({b["business_id"]: b for b in extras})
    rows = []
    pages = out / "public-sources"
    for (sid, bid, stype, title, pub, url, role, route, signal, conf, notes, body) in SOURCES:
        b = biz[bid]
        contact = b["public_email"] if route == "email" else "contact form"
        rows.append({"source_id": sid, "business_id": bid, "source_type": stype, "title": title, "published": pub, "url": url,
                     "decision_maker_role": role, "contact_route": contact, "signal": signal, "confidence": conf, "notes": notes})
        contact_line = (f"Contact: {b['public_email']}, {b['public_phone']}" if route == "email"
                        else f"Contact: the contact form at {b['website']}/contact")
        page = (f"# {title}\n\n"
                f"Saved copy of a fictional public page for the QWELL Impact Lab. None of it is real.\n\n"
                f"- Source type: {stype}\n- Published: {pub}\n- URL: {url}\n- Business named: {b['name']}\n"
                f"- Business website: {b['website']}\n\n"
                f"{body}\n\n{contact_line}\n")
        write_text(pages / f"{sid}.md", page)
    write_csv(pages / "index.csv", rows, ["source_id", "business_id", "source_type", "title", "published", "url",
                                          "decision_maker_role", "contact_route", "signal", "confidence", "notes"])
    write_csv(out / "prospects_extra.csv", extras, list(extras[0].keys()))
    return rows


# --------------------------------------------------------------------------- 7. prospect notes

NOTES = [
    # (id, at, business_id, kind, direction, channel, from_role, text, source_id)
    ("PN01", "2026-11-17T10:20:00-06:00", "BX03", "outreach", "out", "email", "QWELL volunteer (CRO's team)",
     "First email to Cedar Studio: thanked them for the posters they printed for the trans youth art show and asked if "
     "they'd like to offer a reward in GREATER.", "PS010"),
    ("PN02", "2026-11-24T13:05:00-06:00", "B0044", "reply", "in", "email", "Studio director",
     "We talked it over and we'd love to offer a free class for 1,000 points. Do you need anything from us before January?",
     "PS024"),
    ("PN03", "2026-11-30T16:40:00-06:00", "B0011", "reply", "in", "email", "Owner",
     "Sorry for the slow reply, brunch season. We're interested. Can you tell us who redeems the rewards? We'd like to "
     "follow up with them and invite them back.", "PS025"),
    ("PN04", "2026-12-02T11:15:00-06:00", "B0076", "field_note", "internal", "in_person", "QWELL volunteer",
     "Walked past Nopal & Bloom. They have a new Pride flag in the window and a flyer for their ramen night. Worth "
     "reaching out again?", "PS001"),
    ("PN05", "2026-12-04T09:02:00-06:00", "B0034", "auto_reply", "in", "email", "Automatic reply",
     "Thanks for your note. We're closed for a family holiday and back on January 4. We'll reply then.", "PS031"),
    ("PN06", "2026-12-07T15:30:00-06:00", "BX02", "introduction", "internal", "in_person", "QWELL volunteer",
     "Met the owner of Blue Lantern, a coffee shop in Round Rock, at a small-business mixer. Friendly, hosts community "
     "events in the back room. Said they'd email us about sponsoring.", "PS009"),
    ("PN07", "2026-12-08T08:45:00-06:00", "BX03", "opt_out", "in", "email", "Studio director",
     "Please stop contacting us. We're not interested, and we'd rather not get follow-ups.", "PS010"),
    ("PN08", "2026-12-08T14:10:00-06:00", "B0097", "reply", "in", "email", "Owner",
     "We're in! Who do we send our logo to? Also, can we get a table at your next event?", "PS026"),
    ("PN09", "2026-12-09T17:25:00-06:00", "B0098", "meeting_note", "internal", "phone", "CRO",
     "Call with the owner of The Tidepool Goods. Interested in a 500-point reward (a free tote with any book). Asked how "
     "much foot traffic other partners get from GREATER before deciding.", "PS027"),
    ("PN10", "2026-12-10T10:30:00-06:00", "BX01", "introduction", "in", "email", "QWELL board member",
     "Introducing you to the community programs manager at Juniper Co-op in San Marcos. Their round-up program supported "
     "an LGBTQIA+ youth center this year, and they're curious about GREATER's pilot.", "PS008"),
    ("PN11", "2026-12-10T12:00:00-06:00", "B0018", "reply", "in", "email", "Practice manager",
     "We're a therapy practice. If we offer a reward, is there any way patient information ends up with you or with us "
     "through the app? We need to be careful.", ""),
    ("PN12", "2026-12-11T16:50:00-06:00", "BX02", "request_for_terms", "in", "email", "Owner",
     "Quick question before we go further: does $500 buy exclusive naming rights? Something like 'GREATER Round Rock, "
     "presented by Blue Lantern.'", "PS009"),
    ("PN13", "2026-12-11T18:05:00-06:00", "B0155", "reply", "in", "email", "Owner",
     "Not right now, December is our busiest month. Maybe after Valentine's Day? Check back in March.", "PS028"),
    ("PN14", "2026-12-14T09:40:00-06:00", "BX01", "reply", "in", "email", "Community programs manager",
     "Thanks for the intro! Could you send a one-page sponsorship overview by Friday? Our committee meets next week.", "PS008"),
]


def build_prospect_notes(businesses, extras, out):
    names = {b["business_id"]: b["name"] for b in businesses + extras}
    rows = []
    for (nid, at, bid, kind, direction, channel, who, text, sid) in NOTES:
        rows.append({"note_id": nid, "at": at, "business_id": bid, "business_name": names[bid], "kind": kind,
                     "direction": direction, "channel": channel, "from_role": who, "text": text, "source_id": sid or None})
    rows.sort(key=lambda r: (r["at"], r["note_id"]))
    write_jsonl(out / "prospect_notes.jsonl", rows)
    return rows


# --------------------------------------------------------------------------- 8. past emails (voice samples)

FOOTER = ("You're getting this because you gave to QWELL or signed up for updates. To get fewer emails or none, reply "
          "\"stop\" or use the preferences link at the bottom.\n\nQWELL Community Foundation, Austin, Texas. "
          "team@qwell.example")


def build_past_emails(sponsors, updates, out):
    s003 = next(s for s in sponsors if s["sponsor_id"] == "S003")
    pu = {u["update_id"]: u for u in updates}
    first_name = s003["contact_name"].split()[0]
    emails = {
        "2025-12-02-giving-tuesday-2025.md": (
            "It's Giving Tuesday. Here's what your gift does at QWELL", "2025-12-02", "Donors and newsletter subscribers who "
            "opted in to email", "Year-end giving",
            "Hi {first_name},\n\nToday is Giving Tuesday, and we're asking our community for help.\n\nSince 2018, QWELL "
            "has asked LGBTQIA+ people in Austin how they're doing. One answer keeps coming back: a lot of us feel alone. "
            "So we're building GREATER, a free app that helps you find places where you're welcome and people who have your "
            "back.\n\nA gift today helps us finish it. Any amount helps, and a monthly gift helps us plan ahead.\n\n"
            "If you can give, you can do it here: "
            "https://qwell.example/give\n\nIf now isn't the time, that's okay. We're glad you're here.\n\nWith thanks,\n"
            "The QWELL team"),
        "2025-12-16-year-end-2025.md": (
            "Before the year ends", "2025-12-16", "Donors who opted in to email, minus anyone who gave on Giving Tuesday",
            "Year-end giving",
            "Hi {first_name},\n\nThis was a big year for QWELL. We moved GREATER from sketches to a working app, and "
            "volunteers tested it at meetups across the city.\n\nNext year we open the beta. To get there, we need to "
            "finish the rewards system so local businesses can thank members for showing up.\n\nIf you'd like to help "
            "before December 31, here's the link: https://qwell.example/give\n\n"
            "You'll get a receipt by email right away.\n\nThank you for being part of this,\nThe QWELL team"),
        "2026-06-03-pride-2026.md": (
            "Happy Pride from QWELL", "2026-06-03", "Donors, volunteers and newsletter subscribers who "
            "opted in to email", "Pride 2026 appeal",
            "Hi {first_name},\n\nHappy Pride from QWELL.\n\nThis month you'll see rainbow logos everywhere. Some of those "
            "businesses show up for our community all year, and GREATER helps you find them. Members vouch for the places "
            "where they felt welcome, and partner businesses offer rewards for showing up.\n\nThis Pride, we're raising money "
            "to bring more partners into the app before the Austin pilot. Every gift helps us sign up businesses in "
            "neighborhoods that don't have any yet.\n\nGive here: https://qwell.example/pride\n\nCome find us at the Pride "
            "booth, too. We'd love to meet you.\n\nThe QWELL team"),
        "2026-08-25-sponsor-thank-you.md": (
            "Thank you for sponsoring QWELL", "2026-08-25", f"{s003['name']} ({s003['sponsor_id']}), sponsor contact",
            "Sponsor stewardship",
            f"Hi {first_name},\n\nThank you for joining QWELL as a {s003['tier']} sponsor. We're really glad to have "
            f"{s003['name']} with us.\n\nHere's what happens next:\n\n- Your name goes on our website's sponsor page this "
            "week.\n- You'll be mentioned in our next newsletter.\n- Each month, we'll send you a short report with totals, "
            "such as how many people saw your mention. We never share anything about individual members.\n\nIf you'd like to "
            "come to a community meetup and see GREATER in action, just say the word.\n\nWith thanks,\nQWELL's Chief "
            "Revenue Officer"),
        "2026-10-07-newsletter-excerpt.md": (
            "QWELL in October: what members did in September", "2026-10-07", "Newsletter subscribers (excerpt from the "
            "program update section)", "Program update",
            "Here's what you helped make happen in September.\n\n"
            f"{pu['PU01']['body']}\n\n"
            "Members are also vouching for new places every week. If you've been somewhere that made you feel welcome, "
            "vouch for it in GREATER so others can find it.\n\nThe numbers above come from our September records and were "
            "checked by the lead who runs the program."),
        "2026-10-09-volunteer-thank-you.md": (
            "Thank you for Tuesday", "2026-10-09", "Volunteers who signed in at the October volunteer day",
            "Volunteer stewardship",
            "Hi {first_name},\n\nThank you for coming out to the volunteer day in Cherrywood on Tuesday. "
            f"You were one of {pu['PU02']['numbers_cited'][0]['value']} people who showed up.\n\nThe next volunteer day is in November. "
            "We'll send the date and sign-up link as soon as it's set.\n\nIf you'd like to help in other ways, like "
            "editing, design or event setup, just reply and tell us what you enjoy.\n\nSee you soon,\nThe QWELL team"),
    }
    for name, (subject, sent, audience, purpose, body) in emails.items():
        text = (f"# {subject}\n\n"
                f"Fictional past QWELL email, written as a voice sample for the Impact Lab.\n\n"
                f"- From: QWELL Community Foundation <team@qwell.example>\n- Sent: {sent}\n- Audience: {audience}\n"
                f"- Purpose: {purpose}\n\n---\n\n{body}\n\n---\n\n{FOOTER}\n")
        write_text(out / "past-emails" / name, text)
    return len(emails)


# --------------------------------------------------------------------------- build

def build(data_dir: Path) -> dict:
    data_dir = Path(data_dir)
    rng = random.Random(20261214 + OFFSET)
    out = data_dir / "fundraising" / "track2"
    donors = {d["donor_id"]: d for d in read_csv(data_dir / "fundraising" / "donors.csv")}
    gifts = read_csv(data_dir / "fundraising" / "gifts.csv")
    businesses = read_csv(data_dir / "shared" / "businesses.csv")
    sponsors = read_csv(data_dir / "shared" / "sponsors.csv")
    events = sorted(read_csv(data_dir / "impact" / "events.csv"), key=lambda e: (e["date"], e["event_id"]))

    n_ab, n_bu, info = build_exports(rng, donors, gifts, out)
    capacity_seed = pick_capacity_seed(rng, donors, events)
    replies, by_key = build_replies(rng, donors, gifts, info, capacity_seed, out)
    updates = build_program_updates(data_dir, out)
    capacity = build_capacity(rng, donors, gifts, events, by_key, capacity_seed, out)
    campaigns = build_campaigns(out)
    sources = build_public_sources(businesses, EXTRA_BUSINESSES, out)
    notes = build_prospect_notes(businesses, EXTRA_BUSINESSES, out)
    n_emails = build_past_emails(sponsors, updates, out)
    return {"actblue_rows": n_ab, "betterunite_rows": n_bu, "donor_replies": len(replies), "program_updates": len(updates),
            "capacity_rows": len(capacity), "capacity_donors": len({r["donor_id"] for r in capacity}),
            "campaigns": len(campaigns), "public_sources": len(sources), "prospect_notes": len(notes),
            "past_emails": n_emails}


if __name__ == "__main__":
    print(json.dumps(build(Path(__file__).resolve().parents[2] / "data"), indent=2))
