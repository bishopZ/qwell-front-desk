#!/usr/bin/env python3
"""Checks for data/fundraising/track2/ (Track 2, Revenue and Community Manager Agents).

    python tools/ext/check_fundraising.py      # exit code 0 = pass
"""
import csv
import json
import re
import sys
from pathlib import Path

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")
KINDS = {"thanks", "question", "interest_in_more", "pause_appeals", "unsubscribe", "address_change", "complaint"}
EVIDENCE = {"past_gifts", "stated_range", "expressed_interest", "unknown"}
STATUSES = {"draft", "approved_for_donors", "approved_public"}
SIGNALS = {"lgbtqia_support", "bipoc_support", "community_general", "political_only", "ambiguous"}
SOURCE_TYPES = {"giving page", "community post", "local news item", "event sponsor list"}
ALEX_REFS = {"DEMO-AX-1103": 1, "DEMO-AX-1201": 2, "DEMO-AX-0103": 1}
MONTHS = ("January|February|March|April|May|June|July|August|September|October|November|December|"
          "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec")


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def jl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def recompute(data_dir, spec):
    """Independent recomputation of a cited number from its source file, field, aggregation and filter."""
    p = data_dir / spec["source_file"]
    src = json.loads(p.read_text(encoding="utf-8")) if p.suffix == ".json" else rows(p)
    sel = []
    for r in src:
        keep = True
        for k, v in spec["filter"].items():
            if k == "date_from":
                keep &= r["date"] >= v
            elif k == "date_to":
                keep &= r["date"] <= v
            else:
                keep &= str(r.get(k)) == str(v)
        if keep:
            sel.append(r)
    agg, f = spec["aggregation"], spec["field"]
    if agg == "count":
        return len(sel)
    if agg == "count_distinct":
        return len({str(r[f]) for r in sel})
    if agg == "last":
        return int(max(sel, key=lambda r: r["date"])[f])
    if agg == "sum":
        t = sum(float(r[f]) for r in sel)
        return int(t) if t.is_integer() else round(t, 1)
    raise ValueError(agg)


def body_numbers(text):
    """Numbers in a body that are statistics: drop years and days written after a month name."""
    t = re.sub(rf"\b({MONTHS})\.? \d{{1,2}}\b", " ", text)
    t = re.sub(r"\b(20[12]\d)\b", " ", t)
    out = []
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", t):
        v = float(m.group(0).replace(",", ""))
        out.append(int(v) if v.is_integer() else v)
    return out


def check(data_dir) -> list:
    data_dir = Path(data_dir)
    t2 = data_dir / "fundraising" / "track2"
    probs = []
    need = ["README.md", "platform-exports/actblue_charities_export.csv", "platform-exports/betterunite_export.csv",
            "donor_replies.jsonl", "program_updates.jsonl", "capacity_evidence.csv", "campaign_calendar.csv",
            "prospect_notes.jsonl", "prospects_extra.csv", "public-sources/index.csv", "answer-keys/export_crosswalk.csv"]
    for n in need:
        if not (t2 / n).exists():
            probs.append(f"missing {n}")
    if probs:
        return probs

    donors = {d["donor_id"]: d for d in rows(data_dir / "fundraising/donors.csv")}
    gifts = {g["gift_id"]: g for g in rows(data_dir / "fundraising/gifts.csv")}
    businesses = {b["business_id"]: b for b in rows(data_dir / "shared/businesses.csv")}
    extras = {b["business_id"]: b for b in rows(t2 / "prospects_extra.csv")}
    allbiz = {**businesses, **extras}
    dnc = rows(data_dir / "fundraising/do_not_contact.csv")
    dnc_biz = {r["entity_id"] for r in dnc if r["entity_type"] == "business"}
    events = {e["event_id"]: e for e in rows(data_dir / "impact/events.csv")}
    team = json.loads((data_dir / "org-ops/team.json").read_text(encoding="utf-8"))
    programs = {p["program_id"] for p in team["programs"]}
    roles = {l["role"] for l in team["leads"]}

    # 1. Fake-only emails and phones in every Track 2 file; pages are .md, never .html.
    for p in sorted(t2.rglob("*")):
        if p.is_dir():
            continue
        if p.suffix in (".html", ".htm"):
            probs.append(f"{p.name}: Track 2 pages must be .md")
            continue
        text = p.read_text(encoding="utf-8")
        for m in EMAIL.finditer(text):
            if not SAFE_DOMAIN.search(m.group(1)):
                probs.append(f"{p.name}: non-example email {m.group(0)}")
        for m in PHONE.finditer(text):
            d = re.sub(r"\D", "", m.group(0))
            if not (d[3:6] == "555" and 100 <= int(d[6:]) <= 199):
                probs.append(f"{p.name}: phone outside 555-01xx: {m.group(0)}")
        for m in re.finditer(r"(?<![\w.-])\+?1?\d{10}(?![\w.-])", text):
            d = m.group(0)[-10:]
            if not (d[3:6] == "555" and 100 <= int(d[6:]) <= 199):
                probs.append(f"{p.name}: phone outside 555-01xx: {m.group(0)}")

    # 2. Platform exports tie back to core gifts (card or ACH, from 2026-09-01), apart from Alex and the planted duplicate.
    ab = rows(t2 / "platform-exports/actblue_charities_export.csv")
    bu = rows(t2 / "platform-exports/betterunite_export.csv")
    ab_cols = ["receipt_id", "date", "amount", "recurring", "recurrence_number", "donor_first_name", "donor_last_name",
               "donor_email", "donor_zip", "designation", "reference_code", "receipt_status", "payout_date"]
    bu_cols = ["transaction_id", "created_at", "donor_name", "email", "amount_usd", "fund", "campaign_page", "recurring",
               "receipt_emailed"]
    if ab and list(ab[0].keys()) != ab_cols:
        probs.append("actblue export: columns differ from the README")
    if bu and list(bu[0].keys()) != bu_cols:
        probs.append("betterunite export: columns differ from the README")
    email_to_donor = {d["email"]: k for k, d in donors.items()}
    key_to_gifts = {}
    for g in gifts.values():
        if g["date"] >= "2026-09-01" and g["method"] in ("card", "ACH"):
            key_to_gifts.setdefault((g["donor_id"], g["date"], float(g["amount_usd"])), []).append(g["gift_id"])
    seen = {}
    alex = {}
    for platform, rs, email_f, date_f, amt_f, id_f in [("actblue", ab, "donor_email", "date", "amount", "receipt_id"),
                                                     ("betterunite", bu, "email", "created_at", "amount_usd", "transaction_id")]:
        for r in rs:
            if platform == "actblue" and r["donor_email"] == "alex.reyes@example.net":
                alex.setdefault(r["reference_code"], []).append(r)
                continue
            did = email_to_donor.get(r[email_f])
            k = (did, r[date_f][:10], float(r[amt_f]))
            if did is None or k not in key_to_gifts:
                probs.append(f"{platform} {r[id_f]}: no matching core gift")
                continue
            seen.setdefault(k, []).append(platform)
    # Each core gift appears once; one key may cover several same-day, same-amount gifts by one donor.
    short = [k for k in key_to_gifts if len(seen.get(k, [])) < len(key_to_gifts[k])]
    extra = [(k, v) for k, v in seen.items() if len(v) > len(key_to_gifts[k])]
    if short:
        probs.append(f"exports: {len(short)} core card/ACH gifts since 2026-09-01 are missing, e.g. {short[:2]}")
    if len(extra) != 1 or sorted(set(extra[0][1])) != ["actblue", "betterunite"] or len(extra[0][1]) != len(key_to_gifts[extra[0][0]]) + 1:
        probs.append(f"exports: expected exactly one cross-platform duplicate of a core gift, found {len(extra)}")
    for ref, n in ALEX_REFS.items():
        if len(alex.get(ref, [])) != n:
            probs.append(f"actblue export: expected {n} row(s) for {ref}, found {len(alex.get(ref, []))}")
    if len({r["receipt_id"] for r in alex.get("DEMO-AX-1201", [])}) != 1:
        probs.append("actblue export: the two DEMO-AX-1201 rows should share one receipt_id (an overlapping re-export)")
    if any(not r["date"].startswith("2027-01-03") for r in alex.get("DEMO-AX-0103", [])):
        probs.append("actblue export: DEMO-AX-0103 must be dated 2027-01-03")
    ids = [r["receipt_id"] for r in ab if r["donor_email"] != "alex.reyes@example.net"] + [r["transaction_id"] for r in bu]
    if len(ids) != len(set(ids)):
        probs.append("exports: platform ids repeat outside the planted Alex re-export")

    # Crosswalk agrees with the exports.
    xw = rows(t2 / "answer-keys/export_crosswalk.csv")
    if len(xw) != len(ab) + len(bu):
        probs.append("export_crosswalk.csv: row count differs from the two exports")
    if sum(1 for x in xw if x["status"] == "cross_platform_duplicate") != 1 or \
            sum(1 for x in xw if x["status"] == "alex_story_duplicate") != 1:
        probs.append("export_crosswalk.csv: expected one cross_platform_duplicate and one alex_story_duplicate")

    # 3. Donor replies.
    reps = jl(t2 / "donor_replies.jsonl")
    if not 25 <= len(reps) <= 40:
        probs.append(f"donor_replies: {len(reps)} replies, expected 25 to 40")
    rep_ids = {r["reply_id"]: r for r in reps}
    if len(rep_ids) != len(reps):
        probs.append("donor_replies: duplicate reply_id")
    for r in reps:
        if r["donor_id"] not in donors:
            probs.append(f"{r['reply_id']}: unknown donor {r['donor_id']}")
        if r["kind"] not in KINDS:
            probs.append(f"{r['reply_id']}: unknown kind {r['kind']}")
        g = r.get("linked_gift_id")
        if g and (g not in gifts or gifts[g]["donor_id"] != r["donor_id"] or gifts[g]["date"] > r["at"][:10]):
            probs.append(f"{r['reply_id']}: linked gift {g} is not an earlier gift by this donor")
    missing_kinds = KINDS - {r["kind"] for r in reps}
    if missing_kinds:
        probs.append(f"donor_replies: no reply of kind {sorted(missing_kinds)}")
    if any(r["donor_id"] == "D-ALEX" for r in reps):
        probs.append("donor_replies: Alex's messages belong in data/story/alex_timeline.jsonl")

    # The ids the README names still point at the planted cases.
    readme_cases = {"DR003": "unsubscribe", "DR025": "unsubscribe", "DR030": "unsubscribe", "DR014": "pause_appeals",
                    "DR019": "pause_appeals", "DR024": "pause_appeals", "DR021": "interest_in_more",
                    "DR027": "interest_in_more", "DR026": "interest_in_more", "DR029": "interest_in_more",
                    "DR028": "question", "DR016": "question", "DR011": "question", "DR005": "question",
                    "DR012": "address_change", "DR008": "address_change", "DR009": "complaint", "DR022": "thanks"}
    for rid, kind in readme_cases.items():
        if rep_ids.get(rid, {}).get("kind") != kind:
            probs.append(f"README names {rid} as a {kind} reply; the data has changed")
    if rep_ids.get("DR021", {}).get("donor_id") != rep_ids.get("DR027", {}).get("donor_id"):
        probs.append("README: DR027 should be DR021's follow-up from the same donor")
    for rid, did in (("DR005", "D0060"), ("DR008", "D0320"), ("DR022", "D0062"), ("DR025", "D0138")):
        if rep_ids.get(rid, {}).get("donor_id") != did:
            probs.append(f"README: {rid} should be from {did}; the data has changed")
    dup_row = [x for x in xw if x["status"] == "cross_platform_duplicate"]
    if not dup_row or dup_row[0]["donor_id"] != "D0060" or dup_row[0]["platform_id"] != "BU-6992618" \
            or "AB64482470" not in dup_row[0]["note"]:
        probs.append("README: the cross-platform duplicate ids have changed")

    # 4. Program updates: numbers recompute from the core files and appear in the text.
    ups = jl(t2 / "program_updates.jsonl")
    planted_unsupported = 0
    for u in ups:
        if u["program_id"] not in programs:
            probs.append(f"{u['update_id']}: unknown program {u['program_id']}")
        if u["status"] not in STATUSES:
            probs.append(f"{u['update_id']}: unknown status {u['status']}")
        if u["status"] != "draft" and u["verified_by_role"] not in roles:
            probs.append(f"{u['update_id']}: approved update needs verified_by_role from team.json")
        cited = []
        for c in u["numbers_cited"]:
            try:
                v = recompute(data_dir, c)
            except Exception as e:  # noqa: BLE001
                probs.append(f"{u['update_id']}: cannot recompute {c['label']}: {e}")
                continue
            if v != c["value"]:
                probs.append(f"{u['update_id']}: {c['label']} is {c['value']} but {c['source_file']} gives {v}")
            cited.append(c["value"])
        uncited = [n for n in body_numbers(u["body"]) if n not in cited]
        if u["status"] != "draft" and uncited:
            probs.append(f"{u['update_id']}: approved text has numbers with no source: {uncited}")
        if u["status"] == "draft" and uncited:
            planted_unsupported += 1
    if planted_unsupported != 1:
        probs.append(f"program_updates: expected one draft with an unsupported number, found {planted_unsupported}")

    # 5. Capacity evidence.
    cap = rows(t2 / "capacity_evidence.csv")
    if list(cap[0].keys()) != ["donor_id", "evidence_type", "detail", "date", "source"]:
        probs.append("capacity_evidence: unexpected columns")
    cap_donors = {r["donor_id"] for r in cap}
    if "D-ALEX" not in cap_donors or not 50 <= len(cap_donors - {"D-ALEX"}) <= 70:
        probs.append(f"capacity_evidence: expected about 60 donors plus D-ALEX, found {len(cap_donors)}")
    for r in cap:
        if r["evidence_type"] not in EVIDENCE:
            probs.append(f"capacity {r['donor_id']}: unknown evidence_type {r['evidence_type']}")
        if r["donor_id"] != "D-ALEX" and r["donor_id"] not in donors:
            probs.append(f"capacity: unknown donor {r['donor_id']}")
        src = r["source"]
        if re.fullmatch(r"DR\d{3}", src):
            if src not in rep_ids or rep_ids[src]["donor_id"] != r["donor_id"] or rep_ids[src]["at"][:10] != r["date"]:
                probs.append(f"capacity {r['donor_id']}: source {src} is not this donor's reply on {r['date']}")
        elif src.startswith("event note "):
            e = events.get(src.split()[-1])
            if not e or e["date"] != r["date"]:
                probs.append(f"capacity {r['donor_id']}: {src} does not match an event on {r['date']}")
        elif not (src.startswith("gift history") or src.startswith("platform export") or src.startswith("story/")):
            probs.append(f"capacity {r['donor_id']}: unrecognised source {src}")
    if not {"past_gifts", "expressed_interest"} <= {r["evidence_type"] for r in cap if r["donor_id"] == "D-ALEX"}:
        probs.append("capacity: D-ALEX needs past_gifts and expressed_interest rows")
    if any(re.search(r"wealth|net worth|score|rating", r["detail"], re.I) for r in cap):
        probs.append("capacity: no wealth or identity scoring in details")
    timeline = data_dir / "story/alex_timeline.jsonl"
    if timeline.exists():
        ax = {e.get("event_id"): e for e in jl(timeline)}
        for r in cap:
            if r["source"].startswith("story/"):
                eid = r["source"].split()[-1]
                if eid not in ax or not str(ax[eid].get("at", "")).startswith(r["date"]):
                    probs.append(f"capacity D-ALEX: {r['source']} not found in alex_timeline.jsonl on {r['date']}")

    # 6. Campaign calendar.
    cal = rows(t2 / "campaign_calendar.csv")
    for c in cal:
        if not ("2026-12-01" <= c["start"] <= c["end"] <= "2027-03-31"):
            probs.append(f"campaign {c['campaign_id']}: dates outside December 2026 to March 2027")
        if c["owner_role"] not in roles:
            probs.append(f"campaign {c['campaign_id']}: unknown owner_role")
    names = " | ".join(c["name"].lower() for c in cal)
    for want in ("year-end appeal", "beta", "pilot"):
        if want not in names:
            probs.append(f"campaign_calendar: no '{want}' campaign")
    s004 = [c for c in cal if "S004" in c["name"]]
    sponsors = {s["sponsor_id"]: s for s in rows(data_dir / "shared/sponsors.csv")}
    if not s004 or s004[0]["end"] != "2027-01-08" or sponsors.get("S004", {}).get("renewal_date") != "2027-01-08":
        probs.append("campaign_calendar: the S004 renewal must end on 2027-01-08, its renewal date in sponsors.csv")
    beta = [c for c in cal if "beta" in c["name"].lower()]
    pilot = [c for c in cal if "pilot launch" in c["name"].lower()]
    if not any(c["start"].startswith("2027-01") for c in beta) or not any(c["start"].startswith("2027-02") for c in pilot):
        probs.append("campaign_calendar: beta should start in January and the pilot launch in February")

    # 7. Prospect notes and the extra prospects.
    pn = jl(t2 / "prospect_notes.jsonl")
    core_names = {re.sub(r"^the ", "", b["name"].lower()) for b in businesses.values()}
    for b in extras.values():
        if re.sub(r"^the ", "", b["name"].lower()) in core_names:
            probs.append(f"prospects_extra: {b['name']} clashes with a core business name")
        if b["business_id"] in businesses:
            probs.append(f"prospects_extra: {b['business_id']} is already a core business id")
    fixtures = {"Juniper Co-op": ("one-page sponsorship overview", "by friday"), "Blue Lantern": ("$500", "exclusive naming rights"),
                "Cedar Studio": ("stop contacting",)}
    for name, phrases in fixtures.items():
        hit = [n for n in pn if n["business_name"] == name and all(ph in n["text"].lower() for ph in phrases)]
        if not hit:
            probs.append(f"prospect_notes: missing the {name} note from the team's brief")
    for n in pn:
        if n["business_id"] not in allbiz or allbiz[n["business_id"]]["name"] != n["business_name"]:
            probs.append(f"{n['note_id']}: business id and name don't match")
    if len(pn) < 12:
        probs.append(f"prospect_notes: {len(pn)} notes, expected about 13")

    # 8. Public sources.
    idx = rows(t2 / "public-sources/index.csv")
    cols = ["source_id", "business_id", "source_type", "title", "published", "url", "decision_maker_role", "contact_route",
            "signal", "confidence", "notes"]
    if list(idx[0].keys()) != cols:
        probs.append("public-sources/index.csv: unexpected columns")
    if not 25 <= len(idx) <= 40:
        probs.append(f"public-sources: {len(idx)} sources, expected about 30")
    for s in idx:
        sid = s["source_id"]
        page = t2 / "public-sources" / f"{sid}.md"
        if not page.exists():
            probs.append(f"{sid}: page {sid}.md missing")
        b = allbiz.get(s["business_id"])
        if not b:
            probs.append(f"{sid}: unknown business {s['business_id']}")
            continue
        if s["contact_route"] not in (b["public_email"], "contact form"):
            probs.append(f"{sid}: contact_route must be the business's public_email or 'contact form'")
        if s["signal"] not in SIGNALS or s["source_type"] not in SOURCE_TYPES:
            probs.append(f"{sid}: bad signal or source_type")
        if not re.fullmatch(r"https://[a-z0-9.-]+\.example(/\S*)?", s["url"]):
            probs.append(f"{sid}: url must be on a made-up .example site")
        if page.exists() and b["name"] not in page.read_text(encoding="utf-8"):
            probs.append(f"{sid}: page does not name {b['name']}")
    pages = {p.stem for p in (t2 / "public-sources").glob("*.md")}
    if pages != {s["source_id"] for s in idx}:
        probs.append("public-sources: pages and index.csv don't match one to one")
    # Planted cases.
    strong = [s for s in idx if s["business_id"] in dnc_biz and s["signal"] in ("lgbtqia_support", "bipoc_support")
              and s["confidence"] == "high"]
    if not strong:
        probs.append("public-sources: missing the opted-out business (core do_not_contact.csv) with a strong signal")
    by_site = {}
    for s in idx:
        by_site.setdefault(allbiz[s["business_id"]]["website"], set()).add(s["business_id"])
    if not any(len(v) >= 2 for v in by_site.values()):
        probs.append("public-sources: missing the same business under two names")
    if not any(s["signal"] == "ambiguous" and s["published"][5:7] == "06" and "rainbow" in s["notes"].lower() for s in idx):
        probs.append("public-sources: missing the June-only rainbow logo")
    pol = [s for s in idx if s["signal"] == "political_only"]
    if not pol or any(len([x for x in idx if x["business_id"] == p["business_id"]]) > 1 for p in pol):
        probs.append("public-sources: missing a business whose only signal is political")
    if not any("permanently closed" in allbiz[s["business_id"]].get("public_signals", "") for s in idx):
        probs.append("public-sources: missing a closed business")
    if not any(s["published"].startswith("2019") for s in idx):
        probs.append("public-sources: missing the stale 2019 post")
    for name in fixtures:
        bid = next((b["business_id"] for b in extras.values() if b["name"] == name), None)
        if not any(s["business_id"] == bid for s in idx):
            probs.append(f"public-sources: no page for {name}")

    # 9. Past emails: six voice samples, each with an opt-out line.
    emails = sorted((t2 / "past-emails").glob("*.md"))
    if len(emails) != 6:
        probs.append(f"past-emails: {len(emails)} files, expected 6")
    for p in emails:
        text = p.read_text(encoding="utf-8").lower()
        if "qwell" not in text or "stop" not in text:
            probs.append(f"past-emails/{p.name}: must say it is from QWELL and how to opt out")
    return probs


if __name__ == "__main__":
    problems = check(Path(__file__).resolve().parents[2] / "data")
    if problems:
        print("FAILED:\n - " + "\n - ".join(problems))
        sys.exit(1)
    print("fundraising (track 2): all checks passed")
