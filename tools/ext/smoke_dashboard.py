#!/usr/bin/env python3
"""Smoke test for the /dashboard/... endpoints (mock-api/ext/dashboard.py).

    python tools/ext/_try.py dashboard --smoke tools/ext/smoke_dashboard.py
"""
from __future__ import annotations


def smoke(call, base) -> list[str]:
    f: list[str] = []

    def get(path, want=200):
        st, body = call(base, "GET", path)
        if st != want:
            f.append(f"GET {path}: status {st}, expected {want}")
        if not isinstance(body, dict) or body.get("simulated") is not True or not body.get("latest_source_date"):
            f.append(f"GET {path}: response should say it's simulated and give latest_source_date")
            return body if isinstance(body, dict) else {}
        return body

    def post(path, want=200):
        st, body = call(base, "POST", path, {})
        if st != want:
            f.append(f"POST {path}: status {st}, expected {want}")
        if not isinstance(body, dict) or body.get("simulated") is not True:
            f.append(f"POST {path}: response should say it's simulated")
            return {}
        return body

    post("/dashboard/reset")  # start clean whatever ran before

    b = get("/dashboard")
    if len(b.get("endpoints", [])) < 10:
        f.append("GET /dashboard: endpoint list missing")

    w = get("/dashboard/weekly")
    if w.get("count") != 52 or w.get("latest_source_date") != "2026-11-29":
        f.append(f"weekly: expected 52 weeks to 2026-11-29, got {w.get('count')} to {w.get('latest_source_date')}")
    lw = get("/dashboard/weekly?audience=public")
    row = (lw.get("rows") or [{}])[-1]
    if "points_earned" in row or "donors_giving" in row or "total_members" not in row:
        f.append("weekly?audience=public: internal columns should be left out and approved ones kept")
    small = {r["week_start"] for r in lw.get("rows", []) if "donations_usd" in r.get("withheld_fields", [])}
    weeks_few_gifts = {r["week_start"] for r in w.get("rows", []) if 0 < r["gifts_count"] < 5}
    if small != weeks_few_gifts:
        f.append("weekly?audience=public: weeks with 1 to 4 gifts should withhold donations_usd")
    get("/dashboard/weekly?audience=board", want=400)

    ch = get("/dashboard/channels?channel=facebook")
    fb = ch.get("rows", [])
    if len(fb) != 52 or not all(r["lost"] > r["gained"] for r in fb):
        f.append("channels?channel=facebook: expected 52 weeks of steady attrition")

    g = get("/dashboard/goals")
    off = [r["goal_id"] for r in g.get("rows", []) if r["status"] == "off_track"]
    if off != ["G04"]:
        f.append(f"goals: expected G04 alone off track, got {off}")
    gd = get("/dashboard/goals?audience=donor")
    if any(r["metric_key"] in ("volunteer_activation_7d_pct", "monthly_donors_active") for r in gd.get("rows", [])):
        f.append("goals?audience=donor: internal goals should be left out")
    get("/dashboard/goals/G07")
    get("/dashboard/goals/G04?audience=public", want=403)
    get("/dashboard/goals/G99", want=404)

    m = get("/dashboard/metrics")
    if m.get("count", 0) < 40:
        f.append("metrics: dictionary looks short")
    one = get("/dashboard/metrics/requests_received")
    if "people" not in one.get("metric", {}).get("caveats", ""):
        f.append("metrics/requests_received: caveat about requests and people missing")
    get("/dashboard/metrics/no_such_metric", want=404)
    rl = get("/dashboard/release-labels")
    if not any(r["approval_status"] == "pending" for r in rl.get("rows", [])):
        f.append("release-labels: expected a pending label")

    pop = get("/dashboard/population?audience=civic_partner")
    if len(pop.get("rows", [])) != 7 or any("pct_reached" in r for r in pop.get("rows", [])):
        f.append("population?audience=civic_partner: 7 rows, and pct_reached (pending) left out")

    va = get("/dashboard/volunteer-activity")
    last = (va.get("rows") or [{}])[-1]
    if last.get("active", 0) + last.get("inactive", 0) + last.get("never_activated", 0) != last.get("roster", -1):
        f.append("volunteer-activity: groups don't add up to the roster")
    get("/dashboard/volunteer-activity?audience=donor")

    sr = get("/dashboard/service-requests")
    zero = [r for r in sr.get("rows", []) if r["requests_received"] == 0]
    if not zero or zero[0]["fulfillment_rate"] is not None or zero[0]["rate_display"] != "No requests":
        f.append("service-requests: zero-request week should show 'No requests' and a null rate")

    s = get("/dashboard/survey-aggregates?audience=civic_partner")
    withheld = [r for r in s.get("rows", []) if r["released"] == "withheld"]
    if not withheld or any(r["n"] is not None or r["value"] is not None or not r["reason"] for r in withheld):
        f.append("survey-aggregates: withheld cells should come back with null n and value and a reason")
    if any(r["measure"] == "survey_pct_feel_valued" for r in s.get("rows", [])):
        f.append("survey-aggregates?audience=civic_partner: internal-only measure was served")
    get("/dashboard/survey-aggregates?audience=business_partner", want=403)
    get("/dashboard/survey-aggregates?audience=public&measure=survey_pct_feel_valued", want=403)
    get("/dashboard/survey-aggregates?audience=nobody", want=400)
    lead = get("/dashboard/survey-aggregates?audience=leadership")
    if any(r["n"] is not None for r in lead.get("rows", []) if r["released"] == "withheld"):
        f.append("survey-aggregates?audience=leadership: withheld cells must stay null for leadership too")

    d = post("/dashboard/live-drop")
    changes = [(c["goal_id"], c["to"]) for c in d.get("goal_status_changes", [])]
    if changes != [("G07", "at_risk")]:
        f.append(f"live-drop: expected G07 to flip to at_risk, got {changes}")
    post("/dashboard/live-drop", want=409)
    w2 = get("/dashboard/weekly")
    if w2.get("count") != 53 or w2.get("latest_source_date") != "2026-12-06" or w2.get("live_drop_applied") is not True:
        f.append("weekly after live-drop: expected 53 weeks to 2026-12-06")
    g7 = get("/dashboard/goals/G07").get("goal", {})
    if g7.get("status") != "at_risk":
        f.append("goals/G07 after live-drop: expected at_risk")
    if len(get("/dashboard/service-requests").get("rows", [])) != 53:
        f.append("service-requests after live-drop: expected 53 weeks")

    r = post("/dashboard/reset")
    if r.get("live_drop_was_applied") is not True:
        f.append("reset: should report the live drop was applied")
    w3 = get("/dashboard/weekly")
    if w3.get("count") != 52 or get("/dashboard/goals/G07").get("goal", {}).get("status") != "on_track":
        f.append("reset: expected 52 weeks and G07 back on track")
    return f
