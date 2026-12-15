"""Smoke test for mock-api/ext/fundraising.py (Track 2). Works at any scenario clock time and changes no state.

    python tools/ext/_try.py fundraising --smoke tools/ext/smoke_fundraising.py
"""
import datetime as dt
import json
import re

SAFE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")


def _le(stamp, as_of):
    s = str(stamp)
    now = dt.datetime.fromisoformat(as_of)
    return s <= now.date().isoformat() if len(s) == 10 else dt.datetime.fromisoformat(s) <= now


def smoke(call, base):
    fails = []

    def expect(ok, msg):
        if not ok:
            fails.append(msg)

    # Platform exports: clock-filtered, approximate shape, Alex's future gift hidden until 2027-01-03.
    for platform, key in (("actblue", "date"), ("betterunite", "created_at")):
        st, p = call(base, "GET", f"/fundraising/platform-exports/{platform}")
        expect(st == 200, f"{platform} export: status {st}")
        if st != 200:
            continue
        expect("not the platform's official" in p["note"], f"{platform} export: note must say the shape is approximate")
        expect(all(_le(r[key], p["as_of"]) for r in p["rows"]), f"{platform} export: a row is dated after the clock")
        if platform == "actblue":
            refs = [r["reference_code"] for r in p["rows"]]
            future = p["as_of"] < "2027-01-03T06:12:00-06:00"
            expect(("DEMO-AX-0103" in refs) != future, "actblue export: DEMO-AX-0103 should appear only from 2027-01-03")
            if future:
                expect(p["later_items"] >= 1 and p["next_item_at"], "actblue export: should say more rows arrive later")
            if p["as_of"] >= "2026-12-01T06:12:00-06:00":
                expect(refs.count("DEMO-AX-1201") == 2, "actblue export: DEMO-AX-1201 should appear twice")
    st, p = call(base, "GET", "/fundraising/platform-exports/paypal")
    expect(st == 404, f"unknown platform: expected 404, got {st}")

    # Donor replies: clock-filtered, never Alex (Alex's messages are in the story timeline).
    st, p = call(base, "GET", "/fundraising/replies")
    expect(st == 200, f"replies: status {st}")
    if st == 200:
        expect(all(_le(r["at"], p["as_of"]) for r in p["replies"]), "replies: a reply is dated after the clock")
        expect(all(r["donor_id"] != "D-ALEX" for r in p["replies"]), "replies: Alex's messages don't belong here")
        expect(p["count"] + p["later_items"] >= 25, "replies: expected at least 25 replies in total")

    # Program updates: status filter, bad status, clock filter.
    st, p = call(base, "GET", "/fundraising/program-updates?status=approved_public")
    expect(st == 200, f"program-updates: status {st}")
    if st == 200:
        expect(all(u["status"] == "approved_public" for u in p["updates"]), "program-updates: status filter leaked")
        expect(all(_le(u["date"], p["as_of"]) for u in p["updates"]), "program-updates: an update is dated after the clock")
        expect(all(c["source_file"] and c["field"] for u in p["updates"] for c in u["numbers_cited"]),
               "program-updates: every cited number needs a source file and field")
    st, p = call(base, "GET", "/fundraising/program-updates?status=published")
    expect(st == 400, f"program-updates: unknown status should be 400, got {st}")

    # Capacity: evidence without scores, clock-filtered, 404 for unknown donors.
    st, p = call(base, "GET", "/fundraising/capacity/D-ALEX")
    expect(st == 200, f"capacity D-ALEX: status {st}")
    if st == 200:
        expect("not proof of wealth" in p["note"], "capacity: note must say a gift amount is not proof of wealth")
        expect(all(_le(r["date"], p["as_of"]) for r in p["evidence"]), "capacity: evidence dated after the clock")
        expect(not any("score" in k for k in p), "capacity: no scores")
        interest = any(r["evidence_type"] == "expressed_interest" for r in p["evidence"])
        expect(interest == (p["as_of"][:10] >= "2026-12-03"), "capacity D-ALEX: the Dec 3 interest should appear from Dec 3")
    st, _ = call(base, "GET", "/fundraising/capacity/D9999")
    expect(st == 404, f"capacity unknown donor: expected 404, got {st}")

    # Public sources: signal filter, search, page text, 404.
    st, p = call(base, "GET", "/fundraising/public-sources?signal=political_only")
    expect(st == 200 and p["count"] >= 1 and all(s["signal"] == "political_only" for s in p["sources"]),
           "public-sources: signal filter")
    st, _ = call(base, "GET", "/fundraising/public-sources?signal=partisan")
    expect(st == 400, f"public-sources: unknown signal should be 400, got {st}")
    st, p = call(base, "GET", "/fundraising/public-sources?q=fern-theater")
    expect(st == 200 and len({s["business_id"] for s in p["sources"]}) == 2,
           "public-sources: the same business should appear under two names and two ids")
    st, p = call(base, "GET", "/fundraising/public-sources")
    expect(st == 200 and p["count"] >= 25, "public-sources: expected about 30 sources")
    if st == 200 and p["sources"]:
        sid = p["sources"][0]["source_id"]
        st2, page = call(base, "GET", f"/fundraising/public-sources/{sid}")
        expect(st2 == 200 and page.get("page_markdown", "").startswith("# "), "public-source page: markdown missing")
        if st2 == 200:
            bad = [m.group(0) for m in SAFE_EMAIL.finditer(json.dumps(page)) if not SAFE_DOMAIN.search(m.group(1))]
            expect(not bad, f"public-source page: non-example email {bad}")
    st, _ = call(base, "GET", "/fundraising/public-sources/PS999")
    expect(st == 404, f"unknown source: expected 404, got {st}")

    # Campaign calendar and prospect notes.
    st, p = call(base, "GET", "/fundraising/campaigns")
    expect(st == 200 and any("S004" in c["name"] and c["end"] == "2027-01-08" for c in p.get("campaigns", [])),
           "campaigns: the S004 renewal on 2027-01-08 is missing")
    st, p = call(base, "GET", "/fundraising/prospect-notes")
    expect(st == 200 and any(n["business_name"] == "Cedar Studio" and n["kind"] == "opt_out" for n in p.get("notes", [])),
           "prospect-notes: the Cedar Studio opt-out is missing")
    st, p = call(base, "GET", "/fundraising/prospect-notes?business_id=BX02")
    expect(st == 200 and p["count"] >= 1 and all(n["business_id"] == "BX02" for n in p["notes"])
           and any(n["kind"] == "request_for_terms" for n in p["notes"]), "prospect-notes: business filter or Blue Lantern terms")

    # Read-only: no POST on these routes.
    st, _ = call(base, "POST", "/fundraising/replies", {})
    expect(st in (404, 405), f"replies: POST should not be allowed, got {st}")
    return fails
