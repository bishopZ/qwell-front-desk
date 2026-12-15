#!/usr/bin/env python3
"""Check Alex's story, the clock and the contact preference files.

    python tools/ext/check_story.py

Prints the problems it finds and exits 1, or prints "story: passed" and exits 0.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PURPOSES = ["fundraising_appeals", "program_updates", "volunteer_asks", "event_invites"]
STATUSES = {"opted_in", "paused", "opted_out", "no_record"}
TRACKS = {"org_ops", "revenue", "dashboards", "privacy"}
KINDS = {"signup", "gift", "receipt_sent", "task_offered", "task_done", "reply", "thank_you", "availability_change", "appeal_sent",
         "giving_interest", "preference_change", "survey_mention", "program_update_received", "tax_summary_request"}
PARTIES = {"alex", "qwell", "platform"}
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-0[56]:00$")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")
ALEX = {"name": "Alex Reyes", "pronouns": "they/them", "email": "alex.reyes@example.net", "phone": "512-555-0142", "zip": "78702",
        "ids": {"person": "P-ALEX", "signup": "SU-ALEX", "volunteer": "V-ALEX", "donor": "D-ALEX"}}
SNAPSHOT_AT = "2026-12-14T09:00:00-06:00"
DONOR_CHANNEL = {"email": "email", "text": "sms", "mail": "mail", "none": "email"}
VOLUNTEER_CHANNEL = {"email": "email", "text": "sms", "Discord": "discord"}


def T(s):
    return dt.datetime.fromisoformat(s)


def rows(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(data_dir) -> list[str]:
    data = Path(data_dir)
    probs: list[str] = []
    ok = lambda cond, msg: cond or probs.append(msg)

    story = data / "story"
    files = [story / "alex_timeline.jsonl", story / "alex_profile.json", story / "clock.json", story / "README.md",
             data / "shared" / "contact_preferences.csv", data / "shared" / "contact_preferences_history.csv"]
    missing = [str(p.relative_to(data)) for p in files if not p.exists()]
    if missing:
        return [f"missing file: {m}" for m in missing]

    # 1. Fake-only emails and phones in every file this area writes.
    for p in files:
        text = p.read_text(encoding="utf-8")
        for m in EMAIL.finditer(text):
            ok(bool(SAFE_DOMAIN.search(m.group(1))), f"{p.name}: non-example email {m.group(0)}")
        for m in PHONE.finditer(text):
            d = re.sub(r"\D", "", m.group(0))
            ok(d[3:6] == "555" and 100 <= int(d[6:]) <= 199, f"{p.name}: phone outside 555-01xx: {m.group(0)}")

    # 2. Clock.
    clock = json.loads((story / "clock.json").read_text(encoding="utf-8"))
    ok(clock["start"] == "2026-11-02T09:00:00-06:00", "clock: start must be 2026-11-02T09:00:00-06:00")
    ok(clock["event_day"] == SNAPSHOT_AT, "clock: event_day must be 2026-12-14T09:00:00-06:00")
    ok(clock["end"] == "2027-01-15T23:59:00-06:00", "clock: end must be 2027-01-15T23:59:00-06:00")
    start, end = T(clock["start"]), T(clock["end"])
    jumps = [T(j["to"]) for j in clock["suggested_jumps"]]
    ok(jumps == sorted(jumps) and all(start <= j <= end for j in jumps), "clock: suggested jumps must be in order and inside start..end")
    ok(len({j["name"] for j in clock["suggested_jumps"]}) == len(jumps), "clock: jump names must be unique")

    # 3. Timeline shape.
    tl = [json.loads(l) for l in (story / "alex_timeline.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ids = [e["event_id"] for e in tl]
    ok(ids == [f"AX-{i:02d}" for i in range(1, len(tl) + 1)], "timeline: event ids must run AX-01, AX-02, ... in order")
    ok([T(e["at"]) for e in tl] == sorted(T(e["at"]) for e in tl), "timeline: events must be in time order")
    by_id = {e["event_id"]: e for e in tl}
    for e in tl:
        i = e["event_id"]
        ok(bool(ISO.match(e["at"])) and e["at"].endswith("-06:00"), f"timeline {i}: 'at' must be ISO with -06:00")
        ok(start - dt.timedelta(hours=1) <= T(e["at"]) <= end, f"timeline {i}: outside the scenario")
        ok(e["kind"] in KINDS, f"timeline {i}: unknown kind {e['kind']}")
        ok(e["channel"] in {"web_form", "platform", "email"}, f"timeline {i}: unknown channel {e['channel']}")
        ok(e["from"] in PARTIES and e["to"] in PARTIES and e["from"] != e["to"], f"timeline {i}: bad from/to")
        ok(bool(e["tracks"]) and set(e["tracks"]) <= TRACKS, f"timeline {i}: tracks must be a non-empty subset of {sorted(TRACKS)}")
        ok(e["refs"].get("person_id") == "P-ALEX", f"timeline {i}: refs.person_id must be P-ALEX")
        for k, v in e["refs"].items():
            ok(v in ALEX["ids"].values() or re.fullmatch(r"DEMO-AX-\d{4}", v), f"timeline {i}: unknown ref {k}={v}")
        ok(e["in_reply_to"] is None or (e["in_reply_to"] in by_id and T(by_id[e["in_reply_to"]]["at"]) < T(e["at"])),
           f"timeline {i}: in_reply_to must name an earlier event")
        if e["from"] == "alex":
            ok(e["from_address"] == ALEX["email"], f"timeline {i}: Alex's address must be {ALEX['email']}")
        if e["to"] == "alex":
            ok(e["to_address"] == ALEX["email"], f"timeline {i}: Alex's address must be {ALEX['email']}")

    def one(kind, day, **must):
        hits = [e for e in tl if e["kind"] == kind and e["at"][:10] == day and all(e[k] == v for k, v in must.items())]
        ok(len(hits) >= 1, f"timeline: missing {kind} on {day} {must or ''}")
        return hits[0] if hits else {"body": "", "subject": "", "refs": {}, "at": ""}

    # 4. The fixed facts from the shared brief.
    s = one("signup", "2026-11-02", channel="web_form", **{"from": "alex"})
    ok(s["at"] == "2026-11-02T08:40:00-06:00", "timeline: Alex's web signup must be at 2026-11-02T08:40:00-06:00")
    ok(s["refs"].get("signup_id") == "SU-ALEX", "timeline: the signup must carry SU-ALEX")
    for frag in ("they/them", ALEX["email"], ALEX["phone"], ALEX["zip"], "40 minutes", "weekday evenings", "Email", "Program updates", "newsletter", "grant"):
        ok(frag in s["body"], f"timeline: signup body should mention {frag!r}")
    gifts = {e["refs"].get("gift_ref"): e for e in tl if e["kind"] == "gift"}
    for ref, day in (("DEMO-AX-1103", "2026-11-03"), ("DEMO-AX-1201", "2026-12-01"), ("DEMO-AX-0103", "2027-01-03")):
        g = gifts.get(ref)
        ok(g is not None and g["at"][:10] == day and "$25.00" in g["body"] and g["refs"].get("donor_id") == "D-ALEX",
           f"timeline: gift {ref} must be $25 on {day} for D-ALEX")
        ok(any(e["kind"] == "receipt_sent" and e["refs"].get("gift_ref") == ref and e["at"][:10] == day and e["to"] == "alex" for e in tl),
           f"timeline: the platform's automatic receipt for {ref} is missing")
    ok(len(gifts) == 3, "timeline: Alex makes exactly three gifts")
    o = one("task_offered", "2026-11-10", **{"from": "qwell"})
    ok("proofread" in o["body"] and "December newsletter" in o["body"] and "30 minutes" in o["body"], "timeline: the 11-10 offer is a ~30 minute December newsletter proofread")
    one("task_done", "2026-11-17", **{"from": "alex"})
    ok(any(e["kind"] == "thank_you" and e["from"] == "qwell" and "2026-11-17" < e["at"][:10] <= "2026-11-20" for e in tl), "timeline: QWELL's thank-you after the proofread is missing")
    a = one("availability_change", "2026-11-24", **{"from": "alex"})
    ok("15 minutes" in a["body"] and "new job" in a["body"], "timeline: the 11-24 email says a new job cuts Alex's time to ~15 minutes")
    gi = one("giving_interest", "2026-12-03", **{"from": "alex"})
    ok("give more" in gi["body"] and not re.search(r"\$\s?\d|\d+\s?(dollars|usd)", gi["body"], re.I), "timeline: the 12-03 note must state no amount")
    pc = one("preference_change", "2026-12-08", **{"from": "alex"})
    ok("pause" in pc["body"] and "program updates" in pc["body"], "timeline: the 12-08 email asks to pause appeals and keep program updates")
    sm = one("survey_mention", "2026-12-10", **{"from": "alex"})
    ok(set(sm["refs"]) == {"person_id"}, "timeline: the survey mention must carry no ids beyond person_id")
    survey_ids = set()
    sr = data / "privacy" / "survey_responses.csv"
    if sr.exists():
        survey_ids = {r["response_id"] for r in rows(sr)}
    blob = "".join(p.read_text(encoding="utf-8") for p in files)
    ok(not re.search(r"\bR\d{5}\b", blob) and not any(i in blob for i in survey_ids), "story: a survey response id appears in the story files")
    ok(not re.search(r"\d", sm["body"]) and "response" not in sm["body"].lower(), "timeline: the survey mention body must hold nothing joinable (no numbers, dates or ids)")
    ok(any(e["kind"] == "program_update_received" and e["at"].startswith("2027-01") for e in tl), "timeline: a January program update is missing")
    upd = next((e for e in tl if e["kind"] == "program_update_received" and e["at"].startswith("2027-01")), None)
    ok(upd is not None and any(e["from"] == "alex" and e["in_reply_to"] == upd["event_id"] for e in tl), "timeline: Alex's reply to the January update is missing")
    ok(sum(1 for e in tl if T(e["at"]) > T(SNAPSHOT_AT)) >= 4, "timeline: expected several dated items after the event day")
    for e in tl:
        if e["kind"] in ("appeal_sent",):
            ok(T(e["at"]) < T(pc["at"] or SNAPSHOT_AT), f"timeline {e['event_id']}: an appeal reaches Alex after the pause")
        if e["kind"] == "program_update_received":
            ok("gift" not in e["body"].lower() and "donat" not in e["body"].lower(), f"timeline {e['event_id']}: a program update to Alex must carry no ask")

    # 5. Profile: fixed facts, history replays to state, agrees with the preference history.
    prof = json.loads((story / "alex_profile.json").read_text(encoding="utf-8"))
    ok(prof["person"] == ALEX, "profile: person facts must match the shared brief exactly")
    ok(prof["as_of"] == SNAPSHOT_AT, "profile: as_of must be the event day")
    for h in prof["history"]:
        ok(h["event_id"] in by_id and by_id[h["event_id"]]["at"] == h["at"], f"profile: history entry {h['path']} points at a wrong event")

    def replay(at):
        st = {}
        for h in prof["history"]:
            if T(h["at"]) <= T(at):
                node = st
                *ps, leaf = h["path"].split(".")
                for p in ps:
                    node = node.setdefault(p, {})
                node[leaf] = h["value"]
        prefs = st.setdefault("contact", {}).setdefault("preferences", {})
        st["contact"]["preferences"] = {p: prefs.get(p, {"status": "no_record", "channel": None, "since": None, "change_id": None}) for p in PURPOSES}
        return st

    st = replay(SNAPSHOT_AT)
    ok(st == prof["state"], "profile: replaying history to as_of does not give state")
    ok(st.get("volunteer", {}).get("availability", {}).get("minutes_per_week") == 15, "profile: availability on the event day must be 15 minutes")
    ok(replay("2026-11-20T00:00:00-06:00")["volunteer"]["availability"]["minutes_per_week"] == 40, "profile: availability before 11-24 must be 40 minutes")
    ok(st.get("giving", {}).get("total_given_usd") == 50 and set(st["giving"].get("gifts", {})) == {"DEMO-AX-1103", "DEMO-AX-1201"},
       "profile: on the event day Alex has given two $25 gifts ($50); the duplicate export row is one gift")
    ok(replay(clock["end"])["giving"]["total_given_usd"] == 75, "profile: by the end Alex has given $75")
    ok(st.get("giving", {}).get("capacity", {}).get("stated_amount") is None, "profile: Alex never states an amount")
    cp = st["contact"]["preferences"]
    ok(cp["fundraising_appeals"]["status"] == "paused" and cp["program_updates"]["status"] == "opted_in", "profile: appeals paused, program updates on")
    ok("survey" not in json.dumps(st).lower(), "profile: state must hold nothing about the survey")

    # 6. Contact preferences: snapshot covers everyone, follows the core flags, and the history replays to it.
    snap = rows(data / "shared" / "contact_preferences.csv")
    hist = rows(data / "shared" / "contact_preferences_history.csv")
    ok(list(snap[0].keys()) == ["entity_type", "entity_id", "email", "purpose", "status", "channel", "updated_at", "source"],
       "contact_preferences.csv: wrong columns")
    donors = rows(data / "fundraising" / "donors.csv")
    vols = rows(data / "org-ops" / "volunteers.csv")
    dnc = rows(data / "fundraising" / "do_not_contact.csv")
    dnc_donors = {r["entity_id"] for r in dnc if r["entity_type"] == "donor"}
    ok(dnc_donors == {d["donor_id"] for d in donors if d["do_not_contact"] == "True"}, "core: do_not_contact.csv and donors.csv disagree")
    by = defaultdict(dict)
    for r in snap:
        ok(r["purpose"] in PURPOSES and r["status"] in STATUSES, f"contact_preferences {r['entity_id']}: bad purpose/status")
        ok(r["purpose"] not in by[r["entity_id"]], f"contact_preferences {r['entity_id']}: duplicate {r['purpose']}")
        by[r["entity_id"]][r["purpose"]] = r
        ok((r["status"] == "no_record") == (r["updated_at"] == ""), f"contact_preferences {r['entity_id']}: updated_at must be blank exactly when no_record")
        ok(r["updated_at"] == "" or bool(ISO.match(r["updated_at"])), f"contact_preferences {r['entity_id']}: bad updated_at")
    for d in donors:
        got = by.get(d["donor_id"], {})
        ok(len(got) == 4 and all(g["email"] == d["email"] and g["entity_type"] == "donor" for g in got.values()), f"contact_preferences: donor {d['donor_id']} needs 4 rows")
        if len(got) != 4:
            continue
        if d["donor_id"] in dnc_donors:
            ok(all(g["status"] == "opted_out" for g in got.values()), f"contact_preferences: do-not-contact donor {d['donor_id']} must be opted_out for everything")
        elif d["email_opt_in"] != "True":
            ok(all(got[p]["status"] == "opted_out" for p in ("fundraising_appeals", "program_updates", "event_invites")),
               f"contact_preferences: donor {d['donor_id']} has email_opt_in=False but is not opted_out")
        else:
            ok(got["program_updates"]["status"] == "opted_in" and got["event_invites"]["status"] == "opted_in",
               f"contact_preferences: donor {d['donor_id']} opted in but program updates/invites are off")
            ok(got["program_updates"]["channel"] == DONOR_CHANNEL[d["preferred_channel"]], f"contact_preferences: donor {d['donor_id']} channel")
    for v in vols:
        got = by.get(v["volunteer_id"], {})
        ok(len(got) == 4 and all(g["email"] == v["email"] and g["entity_type"] == "volunteer" for g in got.values()), f"contact_preferences: volunteer {v['volunteer_id']} needs 4 rows")
        if len(got) == 4:
            ok(got["program_updates"]["status"] == "opted_in" and got["program_updates"]["channel"] == VOLUNTEER_CHANNEL[v["preferred_contact"]],
               f"contact_preferences: volunteer {v['volunteer_id']} program updates/channel")
            ok(got["fundraising_appeals"]["status"] == "no_record", f"contact_preferences: volunteer {v['volunteer_id']} has appeals consent from nowhere")
    alex = by.get("P-ALEX", {})
    ok(len(alex) == 4 and all(a["entity_type"] == "person" and a["email"] == ALEX["email"] for a in alex.values()), "contact_preferences: P-ALEX needs 4 rows")
    if len(alex) == 4:
        ok(alex["fundraising_appeals"]["status"] == "paused" and alex["fundraising_appeals"]["updated_at"].startswith("2026-12-08"),
           "contact_preferences: Alex's appeals must be paused from 2026-12-08")
        ok(alex["program_updates"]["status"] == "opted_in", "contact_preferences: Alex must still get program updates")
    ok(len(snap) == 4 * (len(donors) + len(vols) + 1), "contact_preferences: extra or missing rows")

    planted = [d for d in donors if d["donor_id"] in by and by[d["donor_id"]]["fundraising_appeals"]["status"] in ("paused", "opted_out")
               and by[d["donor_id"]]["program_updates"]["status"] == "opted_in"]
    ok(sum(1 for d in planted if by[d["donor_id"]]["fundraising_appeals"]["status"] == "paused") >= 5,
       "contact_preferences: expected at least 5 donors with appeals paused but program updates on")

    # History: ids, chain, Alex's pause, replay.
    ok([r["change_id"] for r in hist] == [f"CP-{i:05d}" for i in range(1, len(hist) + 1)], "history: change ids must run CP-00001, ... in order")
    ok([T(r["effective_at"]) for r in hist] == sorted(T(r["effective_at"]) for r in hist), "history: changes must be in effective time order")
    last = {}
    for r in hist:
        k = (r["entity_id"], r["purpose"])
        ok(r["old_status"] == last.get(k, "no_record"), f"history {r['change_id']}: old_status does not follow the previous change")
        ok(r["new_status"] in STATUSES - {"no_record"} and r["new_status"] != r["old_status"], f"history {r['change_id']}: not a change")
        ok(bool(ISO.match(r["effective_at"])) and bool(ISO.match(r["recorded_at"])) and T(r["recorded_at"]) >= T(r["effective_at"]),
           f"history {r['change_id']}: bad effective_at/recorded_at")
        last[k] = r["new_status"]
    pause = [r for r in hist if r["entity_id"] == "P-ALEX" and r["purpose"] == "fundraising_appeals" and r["new_status"] == "paused"]
    ok(len(pause) == 1 and pause[0]["effective_at"].startswith("2026-12-08"), "history: Alex's appeal pause must be effective 2026-12-08")
    replayed = {}
    for r in hist:
        if T(r["effective_at"]) <= T(SNAPSHOT_AT):
            replayed[(r["entity_id"], r["purpose"])] = r
    for r in snap:
        h = replayed.get((r["entity_id"], r["purpose"]))
        want = (h["new_status"], h["channel"], h["effective_at"], h["source"]) if h else ("no_record", "", "", "")
        ok((r["status"], r["channel"], r["updated_at"], r["source"]) == want, f"history: does not replay to the snapshot for {r['entity_id']} {r['purpose']}")
    ok(any(T(r["effective_at"]) > T(SNAPSHOT_AT) for r in hist), "history: expected some changes after the event day (for clock demos)")
    ok({r["entity_id"] for r in hist} <= set(by), "history: an entity in the history is missing from the snapshot")

    # The README names every planted donor and every change after the event day.
    readme = (story / "README.md").read_text(encoding="utf-8")
    routine = ("donation checkout", "volunteer signup", "asked not to be contacted")
    named = {r["entity_id"] for r in hist if r["entity_id"] != "P-ALEX" and r["source"] not in routine
             and (r["entity_type"] == "donor" or T(r["effective_at"]) > T(SNAPSHOT_AT))}
    for eid in sorted(named):
        ok(f"`{eid}`" in readme, f"README: planted {eid} is not named in data/story/README.md")

    # Profile preferences agree with the history file.
    ok([p["change_id"] for p in prof["preference_history"]] == [r["change_id"] for r in hist if r["entity_id"] == "P-ALEX"],
       "profile: preference_history must list Alex's rows from contact_preferences_history.csv")
    for p in PURPOSES:
        s_ = alex.get(p, {})
        ok(cp[p]["status"] == s_.get("status") and (cp[p]["since"] or "") == s_.get("updated_at"), f"profile: {p} disagrees with contact_preferences.csv")
    return probs


if __name__ == "__main__":
    problems = check(Path(__file__).resolve().parents[2] / "data")
    for p in problems[:60]:
        print(" -", p)
    print(f"story: {len(problems)} problem(s)" if problems else "story: passed")
    sys.exit(1 if problems else 0)
