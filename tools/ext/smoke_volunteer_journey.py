#!/usr/bin/env python3
"""Smoke test for the /org/ routes (mock-api/ext/org_ops.py).

    python tools/ext/_try.py org_ops --smoke tools/ext/smoke_volunteer_journey.py

Works with the clock at its default start (2026-11-02T09:00:00-06:00). Checks that
signups appear only once submitted, Alex's later placement stays hidden until it happens,
the activation counts match the snapshot file and the example digest, and assignments
are validated and never sent.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

VJ = Path(__file__).resolve().parents[2] / "data" / "org-ops" / "volunteer-journey"


def smoke(call, base) -> list[str]:
    fails: list[str] = []

    def need(ok, msg):
        if not ok:
            fails.append(msg)

    st, clock = call(base, "GET", "/clock")
    now = clock.get("now") if st == 200 and isinstance(clock, dict) else "2026-11-02T09:00:00-06:00"

    # Signups: only those submitted by the clock time, with later changes hidden.
    st, items = call(base, "GET", "/org/signups")
    need(st == 200 and isinstance(items, list) and items, "GET /org/signups should list signups")
    if st == 200:
        need(all(i["submitted_at"] <= now or i["submitted_at"][:10] < now[:10] for i in items), "a signup from after the clock time is listed")
    st, alex = call(base, "GET", "/org/signups/SU-ALEX")
    need(st == 200 and alex.get("email") == "alex.reyes@example.net", "GET /org/signups/SU-ALEX")
    if st == 200 and now[:10] < "2026-11-10":
        need(alex.get("status") == "new" and not alex.get("volunteer_id"), "Alex's placement (Nov 10) leaked before it happened")
    st, _ = call(base, "GET", "/org/signups/SU-9999")
    need(st == 404, "unknown signup should be 404")
    rows = list(csv.DictReader((VJ / "signups.csv").open(encoding="utf-8")))
    future = next((r["signup_id"] for r in reversed(rows) if r["submitted_at"][:10] > now[:10]), None)
    if future:
        st, _ = call(base, "GET", f"/org/signups/{future}")
        need(st == 404, f"{future} isn't submitted yet at the clock time and should be 404")
    st, news = call(base, "GET", "/org/signups?status=new")
    need(st == 200 and all(i["status"] == "new" for i in news), "?status=new filter")

    # Activation: snapshot file and example digest agree with the endpoint.
    st, act = call(base, "GET", "/org/activation?as_of=2026-12-13")
    need(st == 200 and "items" in act, "GET /org/activation?as_of=2026-12-13")
    if st == 200:
        want = {r["person_ref"]: r["status"] for r in csv.DictReader((VJ / "activation_status.csv").open(encoding="utf-8"))}
        got = {i["person_ref"]: i["status"] for i in act["items"]}
        need(got == want, "activation as of 2026-12-13 differs from activation_status.csv")
    st, act = call(base, "GET", "/org/activation?as_of=2026-11-15")
    if st == 200:
        side = json.loads((VJ / "examples" / "weekly-digest-sample.counts.json").read_text(encoding="utf-8"))
        need(all(act["counts"][k] == side[k] for k in ("active", "inactive", "never_activated", "paused", "withdrawn")),
             "activation as of 2026-11-15 differs from the example digest")
        need(len(act["items"]) == side["people"], "people count as of 2026-11-15 differs from the example digest")
    st, act = call(base, "GET", "/org/activation")
    need(st == 200 and act.get("as_of") == now[:10], "activation defaults to the clock date")
    st, _ = call(base, "GET", "/org/activation?status=bogus")
    need(st == 400, "bad ?status should be 400")

    # Opportunities.
    st, opps = call(base, "GET", "/org/opportunities?remote=1&max_minutes=30")
    need(st == 200 and opps and all(o["remote_ok"] is True and o["minutes_needed"] <= 30 for o in opps), "?remote=1&max_minutes=30")
    need(st == 200 and all(o["posted_on"] <= now[:10] for o in opps), "an opportunity posted after the clock date is listed")

    # Onboarding.
    st, steps = call(base, "GET", "/org/onboarding/steps")
    need(st == 200 and len(steps.get("steps", [])) == 6, "GET /org/onboarding/steps should have 6 steps")
    st, onb = call(base, "GET", "/org/onboarding/status")
    need(st == 200 and isinstance(onb, list), "GET /org/onboarding/status")
    if st == 200:
        need(all(all(not o[c] or o[c] <= now[:10] for c in ("welcome_reply_on", "agreement_signed_on", "first_task_done_on")) for o in onb),
             "onboarding shows a step dated after the clock")
    st, onb = call(base, "GET", "/org/onboarding/status?as_of=2026-12-13")
    if st == 200:
        want = {r["person_ref"]: r["stuck_at"] for r in csv.DictReader((VJ / "onboarding_status.csv").open(encoding="utf-8"))}
        need({o["person_ref"]: (o["stuck_at"] or "") for o in onb} == want, "onboarding as of 2026-12-13 differs from onboarding_status.csv")

    # Assignments: validated, stored in memory, never sent.
    open_remote = next((o["opp_id"] for o in opps if o["status"] == "open" and o["due"] >= now[:10]), None) if opps else None
    if open_remote:
        st, res = call(base, "POST", "/org/assignments", {"person_ref": "SU-ALEX", "opp_id": open_remote, "note": "Fits editing help."})
        need(st == 201 and res.get("sent") is False, "POST /org/assignments should create an unsent assignment")
        st, _ = call(base, "POST", "/org/assignments", {"person_ref": "SU-ALEX", "opp_id": open_remote})
        need(st == 409, "a repeated assignment should be 409")
        st, lst = call(base, "GET", "/org/assignments?person_ref=SU-ALEX")
        need(st == 200 and any(a["opp_id"] == open_remote for a in lst), "GET /org/assignments should list it")
    st, _ = call(base, "POST", "/org/assignments", {"person_ref": "SU-ALEX", "opp_id": "OPP-999"})
    need(st == 404, "unknown opp should be 404")
    st, _ = call(base, "POST", "/org/assignments", {"person_ref": "SU-9999", "opp_id": "OPP-302"})
    need(st == 404, "unknown person should be 404")
    if future:
        st, _ = call(base, "POST", "/org/assignments", {"person_ref": future, "opp_id": "OPP-302"})
        need(st == 404, "a signup from after the clock time can't be assigned")
    st, _ = call(base, "POST", "/org/assignments", {"opp_id": "OPP-302"})
    need(st == 400, "missing person_ref should be 400")
    st, paused = call(base, "GET", "/org/signups?status=paused")
    if st == 200 and paused and open_remote:
        st, _ = call(base, "POST", "/org/assignments", {"person_ref": paused[0]["signup_id"], "opp_id": open_remote})
        need(st == 409, "a paused signup must not get an assignment")
    return fails


if __name__ == "__main__":
    print("Run through tools/ext/_try.py org_ops --smoke tools/ext/smoke_volunteer_journey.py")
