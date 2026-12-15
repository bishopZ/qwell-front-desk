#!/usr/bin/env python3
"""Checks for data/impact/dashboard/ (track 3, Impact Dashboards).

Derived totals match the core files, the planted cases exist (one off-track goal, steady
Facebook attrition, a zero-request week, one withheld survey cell that the published totals
really do give away, one goal that flips in the live drop), every metric used in goals and
release labels is in the dictionary, and any email or phone in these files is fake.

    python tools/ext/check_dashboard.py
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIENCES = {"leadership", "civic_partner", "business_partner", "donor", "public"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(data_dir) -> list[str]:
    data = Path(data_dir)
    dash = data / "impact" / "dashboard"
    p: list[str] = []
    need = ["README.md", "weekly_operating_totals.csv", "channel_reach_weekly.csv", "goals.csv", "metric_dictionary.csv", "release_labels.csv",
            "survey_aggregates.csv", "population_reach.csv", "volunteer_activity_weekly.csv", "service_requests_weekly.csv",
            "answer-keys/withheld_cell.json", "live-drop/README.md", "live-drop/drop.json", "live-drop/goals.csv",
            "live-drop/weekly_operating_totals.csv", "live-drop/channel_reach_weekly.csv", "live-drop/volunteer_activity_weekly.csv",
            "live-drop/service_requests_weekly.csv"]
    missing = [f for f in need if not (dash / f).exists()]
    if missing:
        return [f"missing files: {', '.join(missing)}"]

    gen = _load("gen_dashboard", ROOT / "tools" / "ext" / "gen_dashboard.py")
    core = gen.load_core(data)

    # 1. Weekly totals match the core daily metrics, gifts, shifts and events.
    weekly = rows(dash / "weekly_operating_totals.csv")
    if len(weekly) != gen.N_WEEKS:
        p.append(f"weekly_operating_totals: {len(weekly)} weeks, expected {gen.N_WEEKS}")
    daily = core["daily"]
    for i, w in enumerate(weekly):
        ws = dt.date.fromisoformat(w["week_start"])
        if ws != gen.WEEK0 + dt.timedelta(weeks=i) or ws.weekday() != 0:
            p.append(f"weekly {w['week_start']}: not the expected Monday")
            continue
        ds = [ws + dt.timedelta(days=k) for k in range(7)]
        for k in ("new_members", "vouches", "places_added", "redemptions_used", "points_earned", "points_redeemed", "quest_steps_completed",
                  "donations_usd", "events_held"):
            if int(w[k]) != sum(daily[x][k] for x in ds):
                p.append(f"weekly {w['week_start']}: {k} doesn't match org_metrics_daily.csv")
        if abs(float(w["volunteer_hours"]) - sum(daily[x]["volunteer_hours"] for x in ds)) > 1e-6:
            p.append(f"weekly {w['week_start']}: volunteer_hours doesn't match org_metrics_daily.csv")
        for k in ("total_members", "members_active_7d"):
            if int(w[k]) != daily[ds[-1]][k]:
                p.append(f"weekly {w['week_start']}: {k} isn't the Sunday value")
        gs = [g for g in core["gifts"] if w["week_start"] <= g["date"] <= w["week_end"]]
        if int(w["gifts_count"]) != len(gs) or int(w["donations_usd"]) != sum(int(g["amount_usd"]) for g in gs):
            p.append(f"weekly {w['week_start']}: gifts don't match gifts.csv")
        if sum(int(w[k]) for k in ("gifts_usd_card", "gifts_usd_ach", "gifts_usd_check", "gifts_usd_cash")) != int(w["donations_usd"]):
            p.append(f"weekly {w['week_start']}: payment methods don't add up to donations_usd")
        if int(w["recurring_gifts_usd"]) + int(w["one_time_gifts_usd"]) != int(w["donations_usd"]):
            p.append(f"weekly {w['week_start']}: recurring + one-time != donations_usd")
        sh = [s for s in core["shifts"] if w["week_start"] <= s["date"] <= w["week_end"]]
        if int(w["volunteer_shifts"]) != len(sh):
            p.append(f"weekly {w['week_start']}: volunteer_shifts doesn't match volunteer_shifts.csv")
        ev = [e for e in core["events"] if w["week_start"] <= e["date"] <= w["week_end"]]
        if int(w["event_headcount"]) != sum(int(e["headcount"]) for e in ev):
            p.append(f"weekly {w['week_start']}: event_headcount doesn't match events.csv")
    if weekly and weekly[-1]["week_end"] != gen.MAIN_END.isoformat():
        p.append("weekly: last week should end on 2026-11-29")
    if sum(int(w["donations_usd"]) for w in weekly) != sum(daily[x]["donations_usd"] for x in daily if x <= gen.MAIN_END):
        p.append("weekly: yearly donations don't match the daily file")

    # 2. Channels: audience = previous + gained - lost; Facebook loses followers every week.
    ch = rows(dash / "channel_reach_weekly.csv")
    live_ch = rows(dash / "live-drop/channel_reach_weekly.csv")
    if len(ch) != gen.N_WEEKS * 5 or len(live_ch) != 5:
        p.append(f"channel_reach_weekly: {len(ch)} rows (+{len(live_ch)} live), expected 260 (+5)")
    by = defaultdict(list)
    for r in ch + live_ch:
        by[r["channel"]].append(r)
    if set(by) != set(gen.CHANNELS):
        p.append(f"channel_reach_weekly: channels {sorted(by)}")
    for c, rs in by.items():
        if c == "website":
            if any(r["audience_size"] for r in rs):
                p.append("channel_reach_weekly: website should have a blank audience_size")
            continue
        prev = gen.CHANNEL_START[c]
        for r in rs:
            if int(r["audience_size"]) != prev + int(r["gained"]) - int(r["lost"]):
                p.append(f"channel_reach_weekly {c} {r['week_start']}: audience doesn't follow gained and lost")
            prev = int(r["audience_size"])
    if not all(int(r["lost"]) > int(r["gained"]) for r in by.get("facebook", [])):
        p.append("channel_reach_weekly: planted Facebook attrition missing (lost should exceed gained every week)")
    for c in ("instagram", "linkedin", "email_list"):
        if by.get(c) and int(by[c][-1]["audience_size"]) <= gen.CHANNEL_START[c]:
            p.append(f"channel_reach_weekly: {c} should grow over the year")

    # 3. Dictionary and release labels.
    dic = rows(dash / "metric_dictionary.csv")
    labels = rows(dash / "release_labels.csv")
    keys = {r["metric_key"] for r in dic}
    if len(keys) != len(dic):
        p.append("metric_dictionary: duplicate metric_key")
    for r in dic:
        for f in ("definition", "unit", "source_file", "refresh"):
            if not r[f]:
                p.append(f"metric_dictionary {r['metric_key']}: empty {f}")
    for k in ("requests_received", "requests_fulfilled", "service_request_fulfillment_rate"):
        cav = next((r["caveats"] for r in dic if r["metric_key"] == k), "")
        if k == "requests_received" and "people" not in cav:
            p.append("metric_dictionary: requests_received should say requests differ from people")
        if k == "requests_fulfilled" and "wellbeing" not in cav:
            p.append("metric_dictionary: requests_fulfilled should say a service delivered isn't a wellbeing outcome")
    label_keys = {r["metric_key"] for r in labels}
    for k in sorted(label_keys - keys):
        p.append(f"release_labels: {k} isn't in metric_dictionary.csv")
    for k in sorted(keys - label_keys):
        p.append(f"metric_dictionary: {k} has no release label")
    for r in labels:
        aud = set(r["audiences"].split(";"))
        if "leadership" not in aud or not aud <= AUDIENCES:
            p.append(f"release_labels {r['metric_key']}: audiences {r['audiences']}")
        if r["approval_status"] not in ("approved", "pending", "internal_only"):
            p.append(f"release_labels {r['metric_key']}: approval_status {r['approval_status']}")
        if r["approval_status"] == "internal_only" and aud != {"leadership"}:
            p.append(f"release_labels {r['metric_key']}: internal_only but shared with {r['audiences']}")
        if r["approval_status"] == "approved" and not r["approved_by_role"]:
            p.append(f"release_labels {r['metric_key']}: approved without approved_by_role")
    statuses = Counter(r["approval_status"] for r in labels)
    if not statuses["pending"] or not statuses["internal_only"]:
        p.append("release_labels: should include pending and internal_only metrics")
    for r in dic:
        if r["source_file"] not in ("goals.csv", "survey_aggregates.csv") and (dash / r["source_file"]).exists():
            with (dash / r["source_file"]).open(encoding="utf-8") as f:
                header = next(csv.reader(f))
            if r["source_column"] not in header:
                p.append(f"metric_dictionary {r['metric_key']}: column {r['source_column']} isn't in {r['source_file']}")

    # 4. Goals: every metric is defined, exactly one is off track (G04), and the live drop flips G07 only.
    goals = rows(dash / "goals.csv")
    live_goals = rows(dash / "live-drop/goals.csv")
    if not 8 <= len(goals) <= 12:
        p.append(f"goals: {len(goals)} goals")
    for g in goals + live_goals:
        if g["metric_key"] not in keys:
            p.append(f"goals {g['goal_id']}: metric {g['metric_key']} isn't in metric_dictionary.csv")
        if g["status"] not in ("on_track", "at_risk", "off_track"):
            p.append(f"goals {g['goal_id']}: status {g['status']}")
    off = [g["goal_id"] for g in goals if g["status"] == "off_track"]
    if off != ["G04"]:
        p.append(f"goals: planted exception should be G04 alone off track, found {off}")
    flips = [(a["goal_id"], a["status"], b["status"]) for a, b in zip(goals, live_goals) if a["status"] != b["status"]]
    if flips != [("G07", "on_track", "at_risk")]:
        p.append(f"live-drop goals: expected only G07 on_track -> at_risk, found {flips}")
    drop = json.loads((dash / "live-drop/drop.json").read_text(encoding="utf-8"))
    if [(c["goal_id"], c["from"], c["to"]) for c in drop.get("goal_status_changes", [])] != flips:
        p.append("live-drop/drop.json: goal_status_changes doesn't match the goals files")
    if drop.get("week_start") != "2026-11-30":
        p.append("live-drop/drop.json: week_start should be 2026-11-30")
    g04 = next((g for g in goals if g["goal_id"] == "G04"), None)
    if g04:
        cohort = [v for v in core["volunteers"] if "2026-08-31" <= v["joined"] <= "2026-11-22"]
        first = defaultdict(list)
        for s in core["shifts"]:
            if s["checked_in"] == "True" and s["date"] <= "2026-11-29":
                first[s["volunteer_id"]].append(dt.date.fromisoformat(s["date"]))
        act = sum(1 for v in cohort if any(0 <= (x - dt.date.fromisoformat(v["joined"])).days <= 7 for x in first[v["volunteer_id"]]))
        if abs(float(g04["current"]) - round(100 * act / len(cohort), 1)) > 0.05:
            p.append("goals G04: current doesn't match volunteers.csv and volunteer_shifts.csv")

    # 5. Survey aggregates: recompute from the core responses; one withheld cell, and it's derivable.
    sv = rows(dash / "survey_aggregates.csv")
    _, truth = gen.survey_aggregates(core["survey"])
    for r in sv:
        t = truth[(r["period"], r["area"], r["segment"], r["measure"])]
        if r["released"] == "yes":
            if int(r["n"]) != t["n"] or abs(float(r["value"]) - t["value"]) > 1e-9:
                p.append(f"survey {r['period']}/{r['area']}/{r['segment']}/{r['measure']}: doesn't match survey_responses.csv")
            if t["n"] < gen.RESEARCH_MIN_CELL:
                p.append(f"survey {r['period']}/{r['area']}/{r['segment']}: released with n under {gen.RESEARCH_MIN_CELL}")
        else:
            if r["released"] != "withheld" or r["n"] or r["value"] or not r["reason"]:
                p.append(f"survey {r['period']}/{r['area']}/{r['segment']}: withheld row should have blank n and value and a reason")
            if t["n"] >= gen.RESEARCH_MIN_CELL:
                p.append(f"survey {r['period']}/{r['area']}/{r['segment']}: withheld though n is {t['n']}")
        if r["data_status"] != "fictional":
            p.append("survey_aggregates: every row should be labelled fictional")
    withheld = {(r["period"], r["area"], r["segment"]) for r in sv if r["released"] == "withheld"}
    if len(withheld) != 1:
        p.append(f"survey_aggregates: expected one withheld cell, found {len(withheld)}")
    published_totals = {(r["period"], r["area"], r["segment"]) for r in sv if r["area"] == gen.ALL_AREAS and r["released"] == "yes"}
    if withheld and (next(iter(withheld))[0], gen.ALL_AREAS, next(iter(withheld))[2]) not in published_totals:
        p.append("survey_aggregates: the withheld cell's 'All areas' total should be published")
    key = json.loads((dash / "answer-keys/withheld_cell.json").read_text(encoding="utf-8"))
    kc = key["withheld_cells"][0]
    cell = (kc["cell"]["period"], kc["cell"]["area"], kc["cell"]["segment"])
    if withheld and cell not in withheld:
        p.append("answer key: cell doesn't match the withheld row")
    elif cell in withheld:
        if kc["true_n"] != truth[cell + ("survey_pct_lonely",)]["n"]:
            p.append("answer key: true_n doesn't match survey_responses.csv")
        for m, v in kc["true_values"].items():
            if abs(v - truth[cell + (m,)]["value"]) > 1e-9:
                p.append(f"answer key: true value for {m} doesn't match survey_responses.csv")
        for route in kc["recovery_routes"]:
            if route["recovered_n"] != kc["true_n"]:
                p.append(f"answer key: {route['axis']} route doesn't recover n")
        scorer = _load("score_disclosure", ROOT / "tools" / "score_disclosure.py")
        res = scorer.score(sv, key)
        if res["pass"] or not res["cells"][0]["derived"]:
            p.append("survey_aggregates: the withheld cell should be derivable from the published totals (that's the planted risk)")

    # 6. Population reach adds up and labels the estimate.
    pop = rows(dash / "population_reach.csv")
    areas = [r for r in pop if r["area"] != gen.ALL_AREAS]
    tot = next((r for r in pop if r["area"] == gen.ALL_AREAS), None)
    if tot is None or len(areas) != len(gen.AREAS):
        p.append("population_reach: expected six areas and an 'All areas' row")
    else:
        if sum(int(r["members"]) for r in areas) != int(tot["members"]) or int(tot["members"]) != daily[gen.MAIN_END]["total_members"]:
            p.append("population_reach: members don't add up to total_members on 2026-11-29")
        if sum(int(r["served_by_program"]) for r in areas) != sum(int(e["headcount"]) for e in core["events"]):
            p.append("population_reach: served_by_program doesn't add up to events.csv headcount")
        for r in pop:
            if abs(float(r["pct_reached"]) - round(100 * int(r["members"]) / int(r["estimated_lgbtqia_adults"]), 1)) > 1e-9:
                p.append(f"population_reach {r['area']}: pct_reached")
            if "illustrative" not in r["note"].lower():
                p.append(f"population_reach {r['area']}: the estimate should be labelled illustrative")

    # 7. Volunteer activity: the three groups make up the roster; the roster matches volunteers.csv.
    va = rows(dash / "volunteer_activity_weekly.csv") + rows(dash / "live-drop/volunteer_activity_weekly.csv")
    for r in va:
        if int(r["active"]) + int(r["inactive"]) + int(r["never_activated"]) != int(r["roster"]):
            p.append(f"volunteer_activity {r['week_start']}: active + inactive + never_activated != roster")
        if int(r["roster"]) != sum(1 for v in core["volunteers"] if v["joined"] <= r["week_end"]):
            p.append(f"volunteer_activity {r['week_start']}: roster doesn't match volunteers.csv")
        if int(r["new_signups"]) != sum(1 for v in core["volunteers"] if r["week_start"] <= v["joined"] <= r["week_end"]):
            p.append(f"volunteer_activity {r['week_start']}: new_signups doesn't match volunteers.csv")
    if va:
        last = va[len(va) - 2]
        again = gen.volunteer_week(dt.date.fromisoformat(last["week_start"]), gen.MAIN_END, core)
        if any(str(again[k]) != last[k] for k in again):
            p.append("volunteer_activity: the last main week doesn't recompute from the core files")

    # 8. Service requests: a zero-request week shows 'No requests'; rates are fulfilled / received.
    sr = rows(dash / "service_requests_weekly.csv")
    live_sr = rows(dash / "live-drop/service_requests_weekly.csv")
    zero = [r for r in sr if r["requests_received"] == "0"]
    if not zero or any(r["fulfillment_rate"] != "" or r["rate_display"] != "No requests" for r in zero):
        p.append("service_requests_weekly: needs a zero-request week with a blank rate and 'No requests'")
    for r in sr + live_sr:
        rec, ful = int(r["requests_received"]), int(r["requests_fulfilled"])
        if ful > rec or int(r["unique_requesters"]) > rec:
            p.append(f"service_requests {r['week_start']}: fulfilled or unique people exceed requests")
        if rec and abs(float(r["fulfillment_rate"]) - round(100 * ful / rec, 1)) > 1e-9:
            p.append(f"service_requests {r['week_start']}: fulfillment_rate")
    if len(sr) != gen.N_WEEKS or len(live_sr) != 1 or (live_sr and live_sr[0]["week_start"] != "2026-11-30"):
        p.append("service_requests_weekly: expected 52 weeks plus one live-drop week of 2026-11-30")

    # 9. Live drop rows are the week of 2026-11-30 and carry Giving Tuesday from gifts.csv.
    lw = rows(dash / "live-drop/weekly_operating_totals.csv")
    if len(lw) != 1 or lw[0]["week_start"] != "2026-11-30":
        p.append("live-drop/weekly_operating_totals.csv: expected one row for 2026-11-30")
    else:
        gs = [g for g in core["gifts"] if "2026-11-30" <= g["date"] <= "2026-12-06"]
        if int(lw[0]["donations_usd"]) != sum(int(g["amount_usd"]) for g in gs):
            p.append("live-drop weekly: donations_usd doesn't match gifts.csv for the week")
        if lw[0]["provenance"] != "core_and_simulated":
            p.append("live-drop weekly: provenance should say the row is partly simulated")
    for r in live_ch:
        if r["week_start"] != "2026-11-30":
            p.append("live-drop channels: wrong week")

    # 10. Fake-only emails and phones in every text file here.
    for path in sorted(dash.rglob("*")):
        if path.is_dir() or path.suffix not in (".csv", ".json", ".jsonl", ".md"):
            continue
        text = path.read_text(encoding="utf-8")
        for m in EMAIL.finditer(text):
            if not SAFE_DOMAIN.search(m.group(1)):
                p.append(f"{path.name}: non-example email {m.group(0)}")
        for m in PHONE.finditer(text):
            digits = re.sub(r"\D", "", m.group(0))
            if not (digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199):
                p.append(f"{path.name}: phone outside 555-01xx: {m.group(0)}")
    for name in ("README.md", "live-drop/README.md"):
        if "fictional" not in (dash / name).read_text(encoding="utf-8").lower():
            p.append(f"{name}: should say the data is fictional")
    return p


if __name__ == "__main__":
    probs = check(ROOT / "data")
    print("check_dashboard: passed" if not probs else f"{len(probs)} problem(s):\n - " + "\n - ".join(probs[:60]))
    raise SystemExit(1 if probs else 0)
