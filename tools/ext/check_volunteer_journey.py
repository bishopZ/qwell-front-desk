#!/usr/bin/env python3
"""Checks for data/org-ops/volunteer-journey/ (Track 1, the volunteer journey).

Recomputes activation and onboarding from the raw files with its own code (it does not
import the generator), confirms ids link to the core files, Alex matches the fixed facts,
the planted cases exist, the example digest's numbers match the data, and every email
and phone number is fake.

    python tools/ext/check_volunteer_journey.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import statistics
from pathlib import Path

AS_OF = dt.date(2026, 12, 13)
DIGEST_AS_OF = dt.date(2026, 11, 15)
ACTIVE_DAYS = 45
STEP_ORDER = ["welcome_reply_on", "agreement_sent_on", "agreement_signed_on", "workspace_invite_on",
              "first_task_offered_on", "first_task_done_on", "checkin_on"]
STUCK_STEPS = [("welcome_reply", "welcome_reply_on"), ("agreement_signed", "agreement_signed_on"),
               ("workspace_invite", "workspace_invite_on"), ("first_task_offered", "first_task_offered_on"),
               ("first_task_done", "first_task_done_on"), ("checkin", "checkin_on")]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")
HELP = {"Volunteer", "Join the mailing list", "Partner my business", "Donate", "Other"}
PURPOSES = {"volunteer_asks", "program_updates", "event_invites", "fundraising_appeals"}


def _csv(p: Path) -> list[dict]:
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def _activation(people, shifts_by_vol, comp_by_ref, as_of):
    out = {}
    for p in people:
        cs = []
        for s in shifts_by_vol.get(p["volunteer_id"], []):
            if s["checked_in"] == "True" and p["signed_up"] <= _d(s["date"]) <= as_of:
                cs.append(_d(s["date"]))
        cs += [_d(c["completed_on"]) for c in comp_by_ref.get(p["ref"], []) if _d(c["completed_on"]) <= as_of]
        cs.sort()
        if p["status"] in ("paused", "withdrawn") and p["updated"] and p["updated"] <= as_of:
            st = p["status"]
        elif not cs:
            st = "never_activated"
        else:
            st = "active" if (as_of - cs[-1]).days < ACTIVE_DAYS else "inactive"
        out[p["ref"]] = {"status": st, "first": cs[0] if cs else None, "last": cs[-1] if cs else None, "all": cs,
                         "n90": sum(1 for c in cs if (as_of - c).days < 90)}
    return out


def check(data_dir) -> list[str]:
    data_dir = Path(data_dir)
    base = data_dir / "org-ops" / "volunteer-journey"
    problems: list[str] = []

    def need(ok, msg):
        if not ok:
            problems.append(msg)

    files = ["README.md", "signups.csv", "activation_status.csv", "task_completions.csv", "opportunities.csv",
             "onboarding_steps.json", "onboarding_status.csv", "program_notes.md", "examples/weekly-digest-sample.md",
             "examples/weekly-digest-sample.counts.json", "baseline.json"]
    for f in files:
        need((base / f).exists(), f"missing {f}")
    if problems:
        return problems

    # Fake-only emails and phones in every file of this folder.
    for path in sorted(base.rglob("*")):
        if path.is_dir() or path.suffix not in (".csv", ".json", ".jsonl", ".md"):
            continue
        text = path.read_text(encoding="utf-8")
        for m in EMAIL.finditer(text):
            need(bool(SAFE_DOMAIN.search(m.group(1))), f"{path.name}: non-example email {m.group(0)}")
        for m in PHONE.finditer(text):
            digits = re.sub(r"\D", "", m.group(0))
            need(digits[:6] == "512555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 512-555-01xx: {m.group(0)}")
        for m in re.finditer(r"(?<![\w.-])\+?1?\d{10}(?![\w.-])", text):
            digits = m.group(0)[-10:]
            need(digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 555-01xx: {m.group(0)}")

    signups = _csv(base / "signups.csv")
    act_rows = _csv(base / "activation_status.csv")
    comps = _csv(base / "task_completions.csv")
    opps = _csv(base / "opportunities.csv")
    onb = _csv(base / "onboarding_status.csv")
    steps = json.loads((base / "onboarding_steps.json").read_text(encoding="utf-8"))
    baseline = json.loads((base / "baseline.json").read_text(encoding="utf-8"))
    team = json.loads((data_dir / "org-ops" / "team.json").read_text(encoding="utf-8"))
    vols = {v["volunteer_id"]: v for v in _csv(data_dir / "org-ops" / "volunteers.csv")}
    shifts = _csv(data_dir / "org-ops" / "volunteer_shifts.csv")
    donors = {x["email"].lower(): x for x in _csv(data_dir / "fundraising" / "donors.csv")}
    biz_emails = {b["public_email"].lower(): b for b in _csv(data_dir / "shared" / "businesses.csv")}
    roles = {lead["role"] for lead in team["leads"]}
    programs = {p["program_id"] for p in team["programs"]}

    # signups.csv
    ids = [r["signup_id"] for r in signups]
    need(len(ids) == len(set(ids)), "signups: duplicate signup_id")
    need(60 <= len(signups) <= 80, f"signups: expected about 70 rows, got {len(signups)}")
    su = {r["signup_id"]: r for r in signups}
    for r in signups:
        sid = r["signup_id"]
        t = dt.datetime.fromisoformat(r["submitted_at"])
        day = t.date()
        need(dt.date(2026, 9, 1) <= day <= AS_OF, f"{sid}: submitted_at outside 2026-09-01..2026-12-13")
        off = "-06:00" if day >= dt.date(2026, 11, 1) else "-05:00"
        need(r["submitted_at"].endswith(off), f"{sid}: America/Chicago offset should be {off}")
        need(set(r["how_to_help"].split(";")) <= HELP and "Volunteer" in r["how_to_help"], f"{sid}: bad how_to_help")
        need(set(r["ok_to_contact_for"].split(";")) <= PURPOSES, f"{sid}: bad ok_to_contact_for")
        need(r["preferred_contact"] in ("email", "text", "phone"), f"{sid}: bad preferred_contact")
        need(all(re.fullmatch(r"[A-Za-z][A-Za-z' -]*", r[k]) for k in ("first_name", "last_name")), f"{sid}: odd characters in the name")
        need(r["preferred_contact"] == "email" or r["phone"], f"{sid}: prefers {r['preferred_contact']} but gave no phone")
        need(r["status"] in ("new", "contacted", "placed", "paused", "withdrawn"), f"{sid}: bad status")
        need((r["status"] == "placed") == bool(r["volunteer_id"]), f"{sid}: volunteer_id should be set exactly when placed")
        need((r["status"] == "new") == (not r["first_reply_on"]), f"{sid}: new means no first reply, and only new")
        if r["first_reply_on"]:
            need(day <= _d(r["first_reply_on"]) <= AS_OF, f"{sid}: first_reply_on out of order")
        need(day <= _d(r["status_updated"]) <= AS_OF, f"{sid}: status_updated out of order")
        if r["volunteer_id"] and sid != "SU-ALEX":
            v = vols.get(r["volunteer_id"])
            need(v is not None, f"{sid}: volunteer_id {r['volunteer_id']} not in volunteers.csv")
            if v:
                need(v["status"] == "new", f"{sid}: linked volunteer should have status new")
                need(v["email"] == r["email"] and v["first_name"] == r["first_name"] and r["last_name"].startswith(v["last_initial"]),
                     f"{sid}: name or email doesn't match {r['volunteer_id']}")
                need(day <= _d(v["joined"]), f"{sid}: signed up after joining")
    linked = [r["volunteer_id"] for r in signups if r["volunteer_id"]]
    need(len(linked) == len(set(linked)), "signups: a volunteer is linked twice")

    # Alex, per the fixed facts.
    a = su.get("SU-ALEX")
    need(a is not None, "SU-ALEX missing")
    if a:
        need(a["submitted_at"] == "2026-11-02T08:40:00-06:00", "SU-ALEX: submitted_at")
        need((a["first_name"], a["last_name"], a["email"], a["phone"], a["zip"]) ==
             ("Alex", "Reyes", "alex.reyes@example.net", "512-555-0142", "78702"), "SU-ALEX: identity fields")
        need(a["volunteer_id"] == "V-ALEX" and a["preferred_contact"] == "email", "SU-ALEX: V-ALEX link / email preference")
        need("editing" in a["skills_free_text"].lower() and "newsletter" in a["skills_free_text"].lower()
             and "grant" in a["skills_free_text"].lower(), "SU-ALEX: editing help for newsletter and grant copy")
        need("40 minutes a week" in a["availability_free_text"] and "weekday evenings" in a["availability_free_text"], "SU-ALEX: availability")
        need("program_updates" in a["ok_to_contact_for"].split(";"), "SU-ALEX: wants program updates")
        need(a["first_reply_on"] == "2026-11-10", "SU-ALEX: first reply is the task offer on 2026-11-10")
    alex_comp = [c for c in comps if c["person_ref"] == "SU-ALEX"]
    need(len(alex_comp) == 1 and alex_comp[0]["completed_on"] == "2026-11-17" and alex_comp[0]["opp_id"] == "OPP-101",
         "SU-ALEX: one completion, the newsletter proofread on 2026-11-17")
    alex_onb = next((o for o in onb if o["person_ref"] == "SU-ALEX"), {})
    need(alex_onb.get("first_task_offered_on") == "2026-11-10" and alex_onb.get("first_task_done_on") == "2026-11-17",
         "SU-ALEX: onboarding offered 2026-11-10, done 2026-11-17")
    story = data_dir / "story" / "alex_profile.json"
    if story.exists():
        prof = json.loads(story.read_text(encoding="utf-8"))
        task = prof.get("state", {}).get("volunteer", {}).get("tasks", {}).get("newsletter-proofread-december", {})
        if task:
            need(task.get("offered_at", "")[:10] == "2026-11-10" and task.get("completed_at", "")[:10] == "2026-11-17",
                 "SU-ALEX: disagrees with data/story/alex_profile.json")

    # Planted cases.
    def has(pred, msg):
        need(any(pred(r) for r in signups), f"planted case missing: {msg}")
    has(lambda r: r["status"] == "paused" and "january" in r["notes"].lower(), "paused signup waiting until January")
    by_email = {}
    for r in signups:
        by_email.setdefault(r["email"].lower(), []).append(r)
    need(any(len(v) == 2 for v in by_email.values()), "planted case missing: the same person twice")
    has(lambda r: "Partner my business" in r["how_to_help"] and r["email"].lower() in biz_emails, "business wanting to partner (businesses.csv)")
    has(lambda r: "wheelchair" in r["availability_free_text"].lower() or "step-free" in r["availability_free_text"].lower(), "accessibility accommodation")
    has(lambda r: "hablo español" in r["skills_free_text"].lower(), "Spanish-language signup")
    old_new = [r for r in signups if r["status"] == "new" and (AS_OF - _d(r["submitted_at"][:10])).days >= 21]
    need(len(old_new) >= 4, f"planted case missing: several signups weeks old with no reply (found {len(old_new)})")
    has(lambda r: "one-off tasks online" in r["availability_free_text"], "one-off remote tasks only")
    has(lambda r: "Donate" in r["how_to_help"] and r["email"].lower() in donors and r["signup_id"] != "SU-ALEX", "a signup who also donates (donors.csv)")

    # task_completions.csv
    opp_ids = {o["opp_id"] for o in opps}
    for c in comps:
        need(c["opp_id"] in opp_ids, f"{c['completion_id']}: unknown opp_id")
        s = su.get(c["person_ref"])
        need(s is not None, f"{c['completion_id']}: unknown person_ref")
        if s:
            need(_d(s["submitted_at"][:10]) <= _d(c["completed_on"]) <= AS_OF, f"{c['completion_id']}: date out of range")

    # opportunities.csv
    open_opps = [o for o in opps if o["status"] == "open"]
    need(20 <= len(open_opps) <= 30, f"opportunities: expected about 25 open, got {len(open_opps)}")
    for o in opps:
        need(o["program_id"] in programs, f"{o['opp_id']}: unknown program_id")
        need(o["owner_role"] in roles, f"{o['opp_id']}: owner_role not in team.json")
        need(o["status"] == ("filled" if o["closed_on"] and _d(o["closed_on"]) <= AS_OF else "open"), f"{o['opp_id']}: status vs closed_on")
        need(bool(o["voice_cue"]), f"{o['opp_id']}: no voice_cue")
    short_remote = [o for o in open_opps if o["remote_ok"] == "True" and 15 <= int(o["minutes_needed"]) <= 30]
    need(len(short_remote) >= 8, "opportunities: too few remote 15-30 minute tasks")
    titles = " ".join(o["title"].lower() for o in opps)
    for word in ("proofread", "enter", "translate", "listing", "photograph", "set up"):
        need(word in titles, f"opportunities: no task matching '{word}'")

    # onboarding_steps.json
    st_ids = [s["step_id"] for s in steps["steps"]]
    need(st_ids == ["welcome_reply", "agreement_signed", "photo_permission", "workspace_invite", "first_task_offered", "checkin"],
         "onboarding_steps: unexpected steps")
    for s in steps["steps"]:
        for k in ("owner_role", "can_be_automated", "needs_a_person", "draft_message", "minimum_data", "do_not_collect"):
            need(bool(s.get(k)), f"onboarding_steps {s['step_id']}: missing {k}")
        need(s["owner_role"] in roles | {"ops_lead"}, f"onboarding_steps {s['step_id']}: unknown owner_role")
    need(next(s for s in steps["steps"] if s["step_id"] == "photo_permission")["optional"] is True, "photo step must be optional")

    # People and activation (recomputed independently).
    linked_set = set(linked)
    people = [{"ref": r["signup_id"], "signed_up": _d(r["submitted_at"][:10]), "volunteer_id": r["volunteer_id"],
               "status": r["status"], "updated": _d(r["status_updated"])} for r in signups]
    people += [{"ref": vid, "signed_up": _d(v["joined"]), "volunteer_id": vid, "status": "", "updated": None}
               for vid, v in vols.items() if v["status"] == "new" and vid not in linked_set]
    shifts_by_vol = {}
    for s in shifts:
        shifts_by_vol.setdefault(s["volunteer_id"], []).append(s)
    comp_by_ref = {}
    for c in comps:
        comp_by_ref.setdefault(c["person_ref"], []).append(c)
    act = _activation(people, shifts_by_vol, comp_by_ref, AS_OF)
    file_act = {r["person_ref"]: r for r in act_rows}
    need(set(file_act) == set(act), "activation_status: person_refs differ from signups + unlinked new volunteers")
    for ref, a2 in act.items():
        r = file_act.get(ref)
        if not r:
            continue
        exp = {"status": a2["status"], "first_task_on": a2["first"].isoformat() if a2["first"] else "",
               "last_contribution_on": a2["last"].isoformat() if a2["last"] else "",
               "days_to_first_task": str((a2["first"] - next(p for p in people if p["ref"] == ref)["signed_up"]).days) if a2["first"] else "",
               "contributions_90d": str(a2["n90"])}
        for k, v in exp.items():
            need(r[k] == v, f"activation_status {ref}: {k} is {r[k]!r}, recomputed {v!r}")
    need(file_act.get("SU-ALEX", {}).get("status") == "active", "SU-ALEX should be active on 2026-12-13")
    need(any(r["status"] == "inactive" for r in act_rows) and any(r["status"] == "never_activated" for r in act_rows),
         "activation_status: expected inactive and never_activated people")

    # onboarding_status.csv
    onb_by = {o["person_ref"]: o for o in onb}
    expected_onb = {p["ref"] for p in people if p["status"] != "withdrawn"}
    need(set(onb_by) == expected_onb, "onboarding_status: rows should cover everyone except withdrawn signups")
    for o in onb:
        ref = o["person_ref"]
        prev = _d(o["signed_up"])
        for col in STEP_ORDER:
            if o[col]:
                need(prev <= _d(o[col]) <= AS_OF, f"onboarding {ref}: {col} out of order")
                prev = _d(o[col])
        if ref in su:
            need(o["welcome_reply_on"] == su[ref]["first_reply_on"], f"onboarding {ref}: welcome_reply_on != signups.first_reply_on")
        a2 = act.get(ref)
        if a2:
            need(o["first_task_done_on"] == (a2["first"].isoformat() if a2["first"] else ""), f"onboarding {ref}: first_task_done_on != first contribution")
        need(o["photo_permission"] in ("yes", "no", "no_answer", "not_asked"), f"onboarding {ref}: bad photo_permission")
        need((o["workspace_invite_on"] == "") or (o["agreement_signed_on"] != ""), f"onboarding {ref}: invite before agreement")
        # stuck_at recomputed
        s_row = su.get(ref)
        if s_row and s_row["status"] == "paused" and _d(s_row["status_updated"]) <= AS_OF:
            exp_stuck = ("paused", str((AS_OF - _d(s_row["status_updated"])).days))
        else:
            exp_stuck, last = ("", ""), _d(o["signed_up"])
            for step, col in STUCK_STEPS:
                if not o[col]:
                    if step == "agreement_signed" and o["agreement_sent_on"]:
                        last = _d(o["agreement_sent_on"])
                    exp_stuck = (step, str((AS_OF - last).days))
                    break
                last = _d(o[col])
        need((o["stuck_at"], o["stuck_for_days"]) == exp_stuck, f"onboarding {ref}: stuck_at {o['stuck_at']}/{o['stuck_for_days']} vs {exp_stuck}")
    need(any(o["stuck_at"] == "agreement_signed" and o["agreement_sent_on"] and int(o["stuck_for_days"]) >= 12 for o in onb),
         "onboarding: expected an agreement unsigned for 12+ days")
    need(any(o["stuck_at"] == "workspace_invite" for o in onb), "onboarding: expected a missed automatic workspace invite")

    # The example digest matches the data as of 2026-11-15.
    D = DIGEST_AS_OF
    pop = [p for p in people if p["signed_up"] <= D]
    act_d = _activation(pop, shifts_by_vol, comp_by_ref, D)
    counts = {k: sum(1 for v in act_d.values() if v["status"] == k) for k in ("active", "inactive", "never_activated", "paused", "withdrawn")}
    digest = (base / "examples" / "weekly-digest-sample.md").read_text(encoding="utf-8")
    need("example of the format" in digest.lower(), "digest: must say it is an example of the format")
    n_su = sum(1 for p in pop if p["ref"] in su)
    need(f"- In the volunteer pipeline: {len(pop)} ({n_su} website signups and {len(pop) - n_su} volunteers who joined another way)" in digest,
         "digest: pipeline count doesn't match the data")
    for label, k in (("Active", "active"), ("Inactive", "inactive"), ("Never activated", "never_activated"),
                     ("Paused", "paused"), ("Withdrawn", "withdrawn")):
        need(f"- {label}: {counts[k]}\n" in digest, f"digest: {label} should be {counts[k]}")

    def seen(v):
        return bool(v) and _d(v) <= D
    never = [p for p in pop if act_d[p["ref"]]["status"] == "never_activated"]
    no_reply = [p for p in never if not seen(onb_by.get(p["ref"], {}).get("welcome_reply_on", ""))]
    offered = [p for p in never if seen(onb_by.get(p["ref"], {}).get("first_task_offered_on", ""))]
    need(f"- No reply from QWELL yet: {len(no_reply)}" in digest, f"digest: no-reply count should be {len(no_reply)}")
    need(f"- Replied to, no first task offered: {len(never) - len(no_reply) - len(offered)}\n" in digest, "digest: replied-no-offer count")
    need(f"- Offered a first task, not done yet: {len(offered)}\n" in digest, "digest: offered-not-done count")
    wk0 = D - dt.timedelta(days=6)

    def inwk(v):
        return bool(v) and wk0 <= _d(v) <= D
    week = {
        "New website signups": sum(1 for r in signups if inwk(r["submitted_at"][:10])),
        "First replies sent": sum(1 for r in signups if inwk(r["first_reply_on"])),
        "Volunteer agreements signed": sum(1 for o in onb if inwk(o["agreement_signed_on"])),
        "First tasks offered": sum(1 for o in onb if inwk(o["first_task_offered_on"])),
        "First tasks completed": sum(1 for o in onb if inwk(o["first_task_done_on"])),
        "Contributions logged (checked-in shifts and remote tasks)": sum(1 for v in act_d.values() for c in v["all"] if wk0 <= c <= D),
    }
    for label, n in week.items():
        need(re.search(rf"^- {re.escape(label)}: {n}\b", digest, re.M) is not None, f"digest: '{label}' should be {n}")
    side = json.loads((base / "examples" / "weekly-digest-sample.counts.json").read_text(encoding="utf-8"))
    need(all(side.get(k) == v for k, v in counts.items()), "digest counts.json disagrees with the recomputed counts")

    # baseline.json
    need("unverified" in baseline.get("label", "").lower(), "baseline: must be labelled unverified")
    firsts = [(v["first"] - next(p for p in people if p["ref"] == r)["signed_up"]).days for r, v in act.items() if v["first"]]
    need(baseline["computed_from_data"]["median_days_to_first_task"] == statistics.median(firsts), "baseline: median days to first task")
    names = {m["measure"] for m in baseline["january_measures"]}
    for m in ("Share completing a first task within seven days", "Repeat contributions", "Unassigned signups",
              "How often the lead had to intervene"):
        need(m in names, f"baseline: January measure missing: {m}")

    notes = (base / "program_notes.md").read_text(encoding="utf-8")
    for pid in sorted(programs):
        need(f"## {pid} " in notes, f"program_notes: no section for {pid}")
    return problems


if __name__ == "__main__":
    import sys
    found = check(Path(__file__).resolve().parents[2] / "data")
    print("FAILED:\n - " + "\n - ".join(found) if found else "volunteer_journey: all checks passed")
    sys.exit(1 if found else 0)
