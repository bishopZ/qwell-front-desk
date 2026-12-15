#!/usr/bin/env python3
"""Track 1 (Modern Organization Operations): the volunteer journey from website signup
to a first task, plus an example of the Executive Director's Monday digest.

Writes data/org-ops/volunteer-journey/. Reads the core org-ops, fundraising and shared
files to link to them, and never changes them. Standard library only, deterministic:

    python tools/ext/gen_volunteer_journey.py
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import random
import re
import statistics
from pathlib import Path

OFFSET = 201
R = random.Random(20261214 + OFFSET)

REL = Path("org-ops") / "volunteer-journey"
WINDOW_START = dt.date(2026, 9, 1)
AS_OF = dt.date(2026, 12, 13)         # snapshot: end of Sunday Dec 13, the eve of the event
DIGEST_AS_OF = dt.date(2026, 11, 15)  # the example digest is for Monday Nov 16
ACTIVE_DAYS = 45                       # active = a contribution in the last 45 days
DST_END = dt.date(2026, 11, 1)         # America/Chicago: -05:00 before Nov 1, -06:00 from Nov 1

STEPS = ["welcome_reply", "agreement_signed", "workspace_invite", "first_task_offered", "first_task_done", "checkin"]
STEP_COL = {"welcome_reply": "welcome_reply_on", "agreement_signed": "agreement_signed_on",
            "workspace_invite": "workspace_invite_on", "first_task_offered": "first_task_offered_on",
            "first_task_done": "first_task_done_on", "checkin": "checkin_on"}

SIGNUP_FIELDS = ["signup_id", "submitted_at", "first_name", "last_name", "email", "phone", "zip", "how_to_help",
                 "skills_free_text", "availability_free_text", "interests_free_text", "preferred_contact",
                 "ok_to_contact_for", "notes", "status", "volunteer_id", "first_reply_on", "status_updated"]
ACT_FIELDS = ["person_ref", "status", "signed_up", "first_task_on", "last_contribution_on", "days_to_first_task", "contributions_90d"]
ONB_FIELDS = ["person_ref", "signed_up", "welcome_reply_on", "agreement_sent_on", "agreement_signed_on", "photo_permission",
              "workspace_invite_on", "first_task_offered_on", "first_task_done_on", "checkin_on", "stuck_at",
              "stuck_for_days", "stuck_note", "lead_touches"]


# --------------------------------------------------------------------------- helpers

def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def iso_local(day: dt.date, h: int, m: int) -> str:
    off = "-06:00" if day >= DST_END else "-05:00"
    return f"{day.isoformat()}T{h:02d}:{m:02d}:00{off}"


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def ds(x) -> str:
    return x.isoformat() if isinstance(x, dt.date) else (x or "")


def nice(day: dt.date) -> str:
    return f"{day.strftime('%B')} {day.day}"


# --------------------------------------------------------------------------- pools for ordinary signups

FIRST = ["Jordan", "Taylor", "Morgan", "Riley", "Casey", "Quinn", "Rowan", "Sage", "Emerson", "Maya", "Priya", "Diego",
         "Camila", "Mateo", "Sofia", "Jamal", "Aaliyah", "Darius", "Imani", "Kenji", "Mei", "Thao", "Minh", "Omar",
         "Noor", "Elena", "Marcus", "Hannah", "Isaac", "Leah", "Nico", "Ruth", "Simone", "Uma", "Vera", "Xavier",
         "Yara", "Zoe", "Beto", "Carmen", "Desmond", "Esme", "Felix", "Gabe", "June", "Lou", "Nadia", "Oscar",
         "Pilar", "Ramon", "Tess", "Valentina", "Willa", "Ximena", "Bryce", "Celeste", "Dev", "Farah"]
LAST = ["Nguyen", "Garcia", "Martinez", "Johnson", "Patel", "Kim", "Hernandez", "Lopez", "Williams", "Brown", "Davis",
        "Moore", "Thompson", "Rivera", "Flores", "Chen", "Shah", "Ali", "Washington", "Bell", "Price", "Ramos",
        "Sullivan", "Foster", "Hughes", "Wright", "Vega", "Hayes", "Nash", "Owens", "Pham", "Rhodes", "Silva", "Tate",
        "Underwood", "Vasquez", "Wade", "Young", "Zamora", "Abbott", "Banks", "Coleman", "Duarte", "Fischer", "Greer",
        "Ibarra", "Jensen", "Lindqvist", "Morales", "Nakamura"]
ZIPS = ["78702", "78704", "78705", "78721", "78722", "78723", "78741", "78744", "78745", "78751", "78752", "78753",
        "78757", "78758", "78701", "78703", "78731", "78748", "78749", "78660", "78664", "78666", "78613", "78617"]
SKILLS_TXT = [
    "Spreadsheets and data entry. I'm careful with details.",
    "Graphic design, mostly Canva and a little Figma.",
    "I have a truck and can haul tables and supplies.",
    "Event setup. I've helped run a few block parties.",
    "Photography. I have my own camera.",
    "Social media for a small business I used to work at.",
    "I'm a nurse and I know a lot of the local clinics.",
    "Some grant writing from a past job.",
    "Greeting people and running a sign-in table.",
    "Cooking for big groups.",
    "Not sure yet. Happy to learn whatever is useful.",
    "Web stuff: HTML and a bit of React.",
    "Bookkeeping. I do the books for my family's shop.",
    "Research and fact-checking.",
    "I speak Vietnamese and some Spanish.",
    "Tabling at events and talking to strangers.",
    "Teaching. I'm good at explaining things.",
    "Excel and a little Python.",
    "Organizing. I like making checklists.",
    "Writing short posts and captions.",
]
AVAIL_TXT = [
    "Weekday evenings after 6.", "Saturdays, mornings are best.", "One weekend a month.",
    "Pretty flexible, I work from home.", "Sunday afternoons.", "A few hours a month.",
    "Weekday lunch hours, from my laptop.", "Evenings and weekends, but not every week.",
    "Tuesdays and Thursdays after work.", "Mornings before 10.", "Once a month or so.",
    "Whenever there's an event.", "About two hours a week.",
    "Not much until after finals in mid-December, then more.",
]
INTEREST_TXT = [
    "Community meetups, especially for people new to Austin.", "Helping people find affirming healthcare.",
    "The GREATER app and partner businesses in my neighborhood.", "Volunteer days.", "The research side. I like data.",
    "Housing help.", "Anything with events.", "Meetups for older folks in the community.", "Legal help resources.",
    "Getting more local businesses on board.", "Whatever you need most.", "Photography at events.",
    "Making the website easier to use.", "Spanish-language outreach.",
]
CORE_SKILL_TXT = {
    "event setup": "event setup", "design": "design", "social media": "social media", "writing": "writing",
    "data entry": "data entry", "photography": "photography", "Spanish": "Spanish", "ASL": "ASL",
    "front desk": "front desk work", "fundraising": "fundraising", "Flutter": "Flutter apps", "React": "React",
    "research": "research", "driving": "driving (I have a car)", "translation": "translation",
    "accounting": "accounting", "law": "legal research",
}
CORE_AVAIL_TXT = {
    "weekday evenings": "Weekday evenings.", "weekends": "Weekends.", "weekday daytime": "Weekdays during the day.",
    "flexible": "Flexible.", "one Saturday a month": "One Saturday a month.",
}


def contact_purposes(extra_events=0.5, extra_updates=0.7, extra_fund=0.2) -> str:
    out = ["volunteer_asks"]
    if R.random() < extra_updates:
        out.append("program_updates")
    if R.random() < extra_events:
        out.append("event_invites")
    if R.random() < extra_fund:
        out.append("fundraising_appeals")
    return ";".join(out)


def how_to_help() -> str:
    out = ["Volunteer"]
    if R.random() < 0.45:
        out.append("Join the mailing list")
    if R.random() < 0.06:
        out.append("Donate")
    if R.random() < 0.05:
        out.append("Other")
    return ";".join(out)


USED_PHONES = {"512-555-0142"}  # Alex's number stays Alex's


def phone(p=0.55) -> str:
    if R.random() >= p:
        return ""
    while True:
        n = f"512-555-0{R.randint(100, 199)}"
        if n not in USED_PHONES:
            USED_PHONES.add(n)
            return n


# --------------------------------------------------------------------------- opportunities

# opp_id, title, program, minutes, skills, remote, schedule, due, owner, voice_cue, posted_on, closed_on
OPPS = [
    ("OPP-101", "Proofread the December newsletter", "P1", 30, "editing;writing", True, "any time before the due date",
     "2026-11-18", "CMO", "Could you give the December newsletter a careful read? It takes about 30 minutes, and you can do it from home whenever suits you.",
     "2026-10-28", "2026-11-17"),
    ("OPP-102", "Host the sign-in table at the East Austin meetup", "P1", 90, "greeting people", False,
     "Wed Dec 16, 6:30 to 8:00 pm", "2026-12-16", "CEO", "Would you welcome people at the door on Wednesday? You'd say hi, hand out name stickers and point people to the coffee.",
     "2026-11-20", ""),
    ("OPP-103", "Check five meetup venues' listings for step-free access details", "P1", 30, "research", True,
     "any time before the due date", "2026-12-31", "CEO", "Could you look up five cafés and note whether their websites say anything about step-free entry? About 30 minutes, all online.",
     "2026-11-25", ""),
    ("OPP-104", "Set up chairs and signs before the January meetup", "P1", 45, "event setup", False,
     "Wed Jan 13, 5:45 to 6:30 pm", "2027-01-13", "CEO", "Can you come 45 minutes early in January to set out chairs and signs? It's a big help to whoever hosts.",
     "2026-12-07", ""),
    ("OPP-105", "Translate the January meetup flyer into Spanish", "P1", 30, "Spanish;translation", True,
     "any time before the due date", "2026-12-28", "CMO", "Would you translate our one-page meetup flyer into Spanish? It's about 120 words.",
     "2026-12-02", ""),
    ("OPP-106", "Write a 100-word recap of the November meetup for the newsletter", "P1", 30, "writing", True,
     "any time before the due date", "2026-12-20", "CMO", "Could you write a short, friendly recap of last month's meetup? No names, just what it was like to be there.",
     "2026-12-01", ""),
    ("OPP-107", "Translate the October meetup flyer into Spanish", "P1", 30, "Spanish;translation", True,
     "any time before the due date", "2026-09-30", "CMO", "Would you translate our one-page meetup flyer into Spanish? It's about 120 words.",
     "2026-09-05", "2026-09-24"),
    ("OPP-108", "Proofread the program summary for the city arts grant letter", "P1", 30, "editing;writing", True,
     "any time before the due date", "2026-12-16", "CRO", "Could you read our one-page program summary for a grant letter and mark anything unclear? About 30 minutes.",
     "2026-12-04", ""),
    ("OPP-201", "Proofread the survey invitation text", "P2", 20, "editing", True, "any time before the due date",
     "2026-12-22", "CTO", "Would you read the short note that invites people to the wellbeing survey? You only see the invitation, never anyone's answers.",
     "2026-11-30", ""),
    ("OPP-202", "Try the new quest wording on your phone and note anything confusing", "P2", 20, "none needed", True,
     "any time before the due date", "2027-01-08", "CTO", "Could you read through a draft question set and tell us where you got stuck? Please don't send us your own answers.",
     "2026-12-03", ""),
    ("OPP-203", "Read the research FAQ page and flag anything unclear", "P2", 15, "editing", True,
     "any time before the due date", "2026-12-31", "CTO", "Got 15 minutes? Read our research FAQ and tell us which question you'd still have.",
     "2026-11-20", ""),
    ("OPP-301", "Photograph a partner place's storefront for its listing", "P3", 30, "photography", False,
     "any time the place is open", "2026-12-31", "CRO", "If you're near one of our partner places, could you take two photos of the front for its listing? No people in the shots, please.",
     "2026-11-16", ""),
    ("OPP-302", "Check that 10 partner listings show the right hours", "P3", 30, "data entry", True,
     "a new batch each week", "2026-12-31", "CRO", "Could you compare 10 listings with each business's own website and note any hours that don't match? About 30 minutes.",
     "2026-11-02", ""),
    ("OPP-303", "Drop off counter signs at three partners in East Austin", "P3", 60, "driving", False,
     "weekday afternoons", "2026-12-18", "CMO", "Could you drop off counter signs at three partner places? They're expecting them, and it takes about an hour by car.",
     "2026-11-20", ""),
    ("OPP-304", "Enter November reward stock counts from partner emails", "P3", 20, "data entry", True,
     "any time before the due date", "2026-12-21", "CRO", "Would you copy a few reward counts from partner emails into our sheet? About 20 minutes.",
     "2026-12-01", ""),
    ("OPP-305", "Translate the partner one-pager into Spanish", "P3", 30, "Spanish;translation", True,
     "any time before the due date", "2027-01-06", "CRO", "Could you translate our one-page partner overview into Spanish? It helps us invite more neighborhood businesses.",
     "2026-12-04", ""),
    ("OPP-306", "Check the directory entries for five places in Round Rock", "P3", 20, "research", True,
     "any time before the due date", "2026-12-31", "CRO", "Could you check five Round Rock listings against each place's website? About 20 minutes.",
     "2026-12-05", ""),
    ("OPP-307", "Check 10 partner listings for current hours (September batch)", "P3", 30, "data entry", True,
     "a new batch each week", "2026-09-30", "CRO", "Could you compare 10 listings with each business's own website and note any hours that don't match? About 30 minutes.",
     "2026-09-10", "2026-09-30"),
    ("OPP-308", "Photograph a partner place downtown for its listing", "P3", 30, "photography", False,
     "any time the place is open", "2026-10-31", "CRO", "If you're downtown, could you take two photos of a partner place's front for its listing? No people in the shots, please.",
     "2026-10-12", "2026-10-25"),
    ("OPP-309", "Check 10 partner listings for current hours (October batch)", "P3", 30, "data entry", True,
     "a new batch each week", "2026-10-31", "CRO", "Could you compare 10 listings with each business's own website and note any hours that don't match? About 30 minutes.",
     "2026-09-28", "2026-10-31"),
    ("OPP-401", "Table host at the December 19 volunteer day (food bank shift)", "P4", 240, "greeting people", False,
     "Sat Dec 19, 9:00 am to 1:00 pm", "2026-12-19", "CEO", "Can you help host our table at the food bank on December 19? It's a four-hour morning shift, and we'll pair you with someone who has done it before.",
     "2026-10-20", ""),
    ("OPP-402", "Set up the welcome table at the December 19 volunteer day", "P4", 45, "event setup", False,
     "Sat Dec 19, 8:15 to 9:00 am", "2026-12-19", "CEO", "Could you come 45 minutes early on December 19 to set up the welcome table? Coffee is on us.",
     "2026-11-09", ""),
    ("OPP-403", "Make the sign-up sheet for the January volunteer day", "P4", 20, "spreadsheets", True,
     "any time before the due date", "2026-12-30", "CEO", "Would you set up a simple sign-up sheet for January's volunteer day? We'll send you the shift times.",
     "2026-12-07", ""),
    ("OPP-404", "Drive supplies to the January volunteer day", "P4", 60, "driving", False,
     "Sat Jan 16, 8:00 to 9:00 am", "2027-01-16", "CEO", "Do you have a car and an hour on January 16? We need help getting supplies to the site.",
     "2026-12-07", ""),
    ("OPP-405", "Take photos at the December 19 volunteer day", "P4", 120, "photography", False,
     "Sat Dec 19, 9:00 to 11:00 am", "2026-12-19", "CMO", "Would you take photos on December 19? Only of people who say yes, and we'll show you how we ask.",
     "2026-11-20", ""),
    ("OPP-501", "Check whether five clinics still offer sliding-scale fees", "P5", 30, "research", True,
     "any time before the due date", "2026-12-31", "CEO", "Could you check five clinic websites and note whether they still list sliding-scale fees? About 30 minutes from home.",
     "2026-11-18", ""),
    ("OPP-502", "Update three housing-help listings from their websites", "P5", 30, "research", True,
     "any time before the due date", "2027-01-08", "CEO", "Would you check three housing-help listings against their own websites and note what changed?",
     "2026-12-02", ""),
    ("OPP-503", "Translate the resource guide's introduction into Spanish", "P5", 30, "Spanish;translation", True,
     "any time before the due date", "2027-01-08", "CEO", "Could you translate the two-paragraph introduction to our resource guide into Spanish?",
     "2026-11-23", ""),
    ("OPP-504", "Proofread the legal-help page", "P5", 15, "editing", True, "any time before the due date",
     "2026-12-23", "CEO", "Got 15 minutes? Our legal-help page could use a fresh pair of eyes.",
     "2026-12-01", ""),
    ("OPP-505", "Enter new clinic suggestions into the directory sheet", "P5", 30, "data entry", True,
     "a new batch each week", "2027-01-15", "CEO", "Could you copy this week's clinic suggestions into our directory sheet? About 30 minutes, any time that week.",
     "2026-10-19", ""),
]
OPP_FIELDS = ["opp_id", "title", "program_id", "minutes_needed", "skills", "remote_ok", "schedule", "due", "owner_role",
              "voice_cue", "status", "posted_on", "closed_on"]


def build_opportunities() -> list[dict]:
    rows = []
    for o in OPPS:
        r = dict(zip(["opp_id", "title", "program_id", "minutes_needed", "skills", "remote_ok", "schedule", "due",
                      "owner_role", "voice_cue", "posted_on", "closed_on"], o))
        r["status"] = "filled" if r["closed_on"] and d(r["closed_on"]) <= AS_OF else "open"
        rows.append(r)
    return rows


# --------------------------------------------------------------------------- signups

def ordinary(day: dt.date, used_names: set) -> dict:
    while True:
        fn, ln = R.choice(FIRST), R.choice(LAST)
        if (fn, ln) not in used_names:
            used_names.add((fn, ln))
            break
    style = R.random()
    local = f"{fn}.{ln}" if style < 0.6 else (f"{fn[0]}{ln}" if style < 0.85 else f"{fn}{ln[0]}")
    ph = phone()
    pc = "email" if not ph else R.choices(["email", "text", "phone"], weights=[55, 38, 7])[0]
    h, m = R.randint(7, 22), R.randint(0, 59)
    return {"submitted_at": iso_local(day, h, m), "first_name": fn, "last_name": ln,
            "email": f"{local.lower()}@example.{R.choice(['org', 'com', 'net'])}", "phone": ph, "zip": R.choice(ZIPS),
            "how_to_help": how_to_help(), "skills_free_text": R.choice(SKILLS_TXT),
            "availability_free_text": R.choice(AVAIL_TXT), "interests_free_text": R.choice(INTEREST_TXT),
            "preferred_contact": pc, "ok_to_contact_for": contact_purposes(), "notes": ""}


def build_signups(core_vols, donors, businesses):
    """Return (signups, onboarding_plan, completions). Each signup carries a private '_key' and '_onb' dict."""
    used_names = {("Alex", "Reyes")}
    out = []

    def add(row, key, onb=None):
        row["_key"] = key
        row["_onb"] = onb or {}
        out.append(row)
        used_names.add((row["first_name"], row["last_name"]))
        return row

    # Alex (fixed facts in COMMON and data/story/alex_profile.json).
    add({"submitted_at": "2026-11-02T08:40:00-06:00", "first_name": "Alex", "last_name": "Reyes",
         "email": "alex.reyes@example.net", "phone": "512-555-0142", "zip": "78702",
         "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Editing. I'm good at catching typos and tightening copy, so the newsletter or grant writing would be a great fit.",
         "availability_free_text": "About 40 minutes a week, on weekday evenings.",
         "interests_free_text": "The newsletter or grant writing. I've wanted to get involved with QWELL for a while. Happy to start small!",
         "preferred_contact": "email", "ok_to_contact_for": "volunteer_asks;program_updates", "notes": "",
         "status": "placed", "volunteer_id": "V-ALEX", "first_reply_on": "2026-11-10", "status_updated": "2026-11-10"},
        "alex", {"welcome": "2026-11-10", "agreement_sent": "", "signed": "", "photo": "not_asked", "invite": "",
                 "offered": "2026-11-10", "done": "2026-11-17", "checkin": "2026-11-18", "touches": 3})

    # Linked to core volunteers whose status is "new": they signed up on the form, then joined the roster.
    by_id = {v["volunteer_id"]: v for v in core_vols}
    linked = [("V0012", 7), ("V0028", 5), ("V0051", 3), ("V0070", 4), ("V0084", 10), ("V0102", 7), ("V0090", 7), ("V0083", 19)]
    for vid, lead in linked:
        v = by_id[vid]
        joined = d(v["joined"])
        day = joined - dt.timedelta(days=lead)
        local = v["email"].split("@")[0]
        last = re.sub(r"\d+", "", local.split(".", 1)[1]).title() if "." in local else v["last_initial"]
        skills = [CORE_SKILL_TXT.get(s, s) for s in v["skills"].split(";")]
        reply = min(joined, day + dt.timedelta(days=R.randint(1, 4)))
        ph = phone(0.8 if v["preferred_contact"] == "text" else 0.4)
        add({"submitted_at": iso_local(day, R.randint(8, 21), R.randint(0, 59)), "first_name": v["first_name"],
             "last_name": last, "email": v["email"], "phone": ph, "zip": R.choice(ZIPS),
             "how_to_help": "Volunteer" + (";Join the mailing list" if R.random() < 0.5 else ""),
             "skills_free_text": "I can help with " + ", ".join(skills) + ".",
             "availability_free_text": CORE_AVAIL_TXT.get(v["availability"], v["availability"]),
             "interests_free_text": R.choice(INTEREST_TXT),
             "preferred_contact": "text" if (v["preferred_contact"] == "text" and ph) else "email",
             "ok_to_contact_for": contact_purposes(), "notes": "",
             "status": "placed", "volunteer_id": vid, "first_reply_on": reply.isoformat(), "status_updated": v["joined"]},
            "linked:" + vid, {"welcome": reply.isoformat()})

    # Planted: a paused signup that asked to wait until January.
    add({"submitted_at": iso_local(dt.date(2026, 10, 7), 19, 12), "first_name": "Tamsin", "last_name": "Vega",
         "email": "tamsin.vega@example.com", "phone": phone(1), "zip": "78745", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Event setup and greeting people. I ran the welcome table at my church for years.",
         "availability_free_text": "Saturdays.", "interests_free_text": "Volunteer days and meetups.",
         "preferred_contact": "text", "ok_to_contact_for": "volunteer_asks;program_updates;event_invites",
         "notes": "Wrote back on 2026-11-12: busy with family and work through the holidays. Asked us to wait until January and not to send volunteer asks before then.",
         "status": "paused", "volunteer_id": "", "first_reply_on": "2026-10-09", "status_updated": "2026-11-12"},
        "paused", {"welcome": "2026-10-09", "agreement_sent": "2026-10-09", "signed": "2026-10-12", "photo": "yes",
                   "invite": "2026-10-12", "offered": "2026-10-20", "done": "", "checkin": "", "touches": 3})

    # Planted: the same person twice (same email apart from capital letters, same phone).
    dup_phone = phone(1)
    add({"submitted_at": iso_local(dt.date(2026, 9, 14), 12, 5), "first_name": "Dana", "last_name": "Okafor",
         "email": "dana.okafor@example.org", "phone": dup_phone, "zip": "78723", "how_to_help": "Volunteer",
         "skills_free_text": "Event setup and driving. I have a hatchback.", "availability_free_text": "Weekends.",
         "interests_free_text": "Volunteer days.", "preferred_contact": "email",
         "ok_to_contact_for": "volunteer_asks;event_invites", "notes": "", "status": "new", "volunteer_id": "",
         "first_reply_on": "", "status_updated": "2026-09-14"}, "dup_first")
    add({"submitted_at": iso_local(dt.date(2026, 10, 26), 20, 31), "first_name": "Dana", "last_name": "Okafor",
         "email": "Dana.Okafor@example.org", "phone": dup_phone, "zip": "78723", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "I signed up in September and didn't hear back, so I'm trying again. Event setup and driving.",
         "availability_free_text": "Weekends, and some weekday evenings now.", "interests_free_text": "Volunteer days and meetups.",
         "preferred_contact": "email", "ok_to_contact_for": "volunteer_asks;program_updates;event_invites", "notes": "",
         "status": "new", "volunteer_id": "", "first_reply_on": "", "status_updated": "2026-10-26"}, "dup_second")

    # Planted: a business that wants to partner, sent through the volunteer form (belongs to revenue).
    biz = next(b for b in businesses if b["business_id"] == "B0008")
    add({"submitted_at": iso_local(dt.date(2026, 11, 5), 14, 22), "first_name": "Rosalind", "last_name": "Teague",
         "email": biz["public_email"], "phone": "", "zip": biz["zip"], "how_to_help": "Volunteer;Partner my business",
         "skills_free_text": f"I own {biz['name']}, a shop in {biz['neighborhood']}.",
         "availability_free_text": "I can't commit to shifts, but the shop is open every day.",
         "interests_free_text": "We'd love to offer GREATER members a discount and maybe host a meetup in the shop. Who do I talk to about partnering?",
         "preferred_contact": "email", "ok_to_contact_for": "program_updates", "notes": "", "status": "new",
         "volunteer_id": "", "first_reply_on": "", "status_updated": "2026-11-05"}, "business")

    # Planted: an accessibility accommodation request.
    add({"submitted_at": iso_local(dt.date(2026, 10, 19), 10, 48), "first_name": "Hollis", "last_name": "Grant",
         "email": "hollis.grant@example.net", "phone": phone(1), "zip": "78757", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Data entry and phone calls. I'm very organized.",
         "availability_free_text": "Weekday mornings. I use a wheelchair, so I need a site with step-free access and a seated task, or something I can do from home.",
         "interests_free_text": "Resource navigation, especially housing help.", "preferred_contact": "email",
         "ok_to_contact_for": "volunteer_asks;program_updates", "notes": "", "status": "contacted", "volunteer_id": "",
         "first_reply_on": "2026-10-22", "status_updated": "2026-10-22"},
        "accessibility", {"welcome": "2026-10-22", "agreement_sent": "2026-10-22", "signed": "2026-10-24", "photo": "no",
                          "invite": "2026-10-24", "offered": "", "done": "", "checkin": "", "touches": 2})

    # Planted: a Spanish-language signup that got an English reply.
    add({"submitted_at": iso_local(dt.date(2026, 11, 8), 21, 15), "first_name": "Marisol", "last_name": "Quintero",
         "email": "marisol.quintero@example.com", "phone": phone(1), "zip": "78744", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Hablo español e inglés. Puedo traducir folletos y ayudar en eventos.",
         "availability_free_text": "Los sábados por la mañana.",
         "interests_free_text": "Recursos de salud y vivienda para familias que hablan español.",
         "preferred_contact": "text", "ok_to_contact_for": "volunteer_asks;program_updates;event_invites",
         "notes": "Replied in English on 2026-11-10 with the agreement link. No answer yet.", "status": "contacted",
         "volunteer_id": "", "first_reply_on": "2026-11-10", "status_updated": "2026-11-10"},
        "spanish", {"welcome": "2026-11-10", "agreement_sent": "2026-11-10", "signed": "", "photo": "no_answer",
                    "invite": "", "offered": "", "done": "", "checkin": "", "touches": 1})

    # Planted: people who signed up weeks ago and never got a reply.
    for i, day in enumerate([dt.date(2026, 9, 8), dt.date(2026, 9, 22), dt.date(2026, 10, 1), dt.date(2026, 10, 13),
                             dt.date(2026, 10, 20), dt.date(2026, 10, 28)]):
        row = ordinary(day, used_names)
        row.update(status="new", volunteer_id="", first_reply_on="", status_updated=day.isoformat())
        add(row, f"no_reply_{i + 1}")

    # Planted: someone who can only do one-off remote tasks, offered an in-person shift.
    add({"submitted_at": iso_local(dt.date(2026, 10, 30), 22, 40), "first_name": "Kit", "last_name": "Delgado",
         "email": "kit.delgado@example.net", "phone": "", "zip": "78704", "how_to_help": "Volunteer",
         "skills_free_text": "Proofreading and spreadsheets.",
         "availability_free_text": "I travel most weeks for work. I can only do small one-off tasks online, 15 to 30 minutes at a time, nothing on a fixed schedule.",
         "interests_free_text": "Whatever you need most.", "preferred_contact": "email",
         "ok_to_contact_for": "volunteer_asks;program_updates",
         "notes": "Offered a table-host shift for December 19 on 2026-11-09. They replied that they can't do in-person shifts.",
         "status": "contacted", "volunteer_id": "", "first_reply_on": "2026-11-03", "status_updated": "2026-11-09"},
        "remote_only", {"welcome": "2026-11-03", "agreement_sent": "2026-11-03", "signed": "2026-11-04", "photo": "no",
                        "invite": "2026-11-04", "offered": "2026-11-09", "done": "", "checkin": "", "touches": 2})

    # Planted: a monthly donor (donors.csv) who also signs up to volunteer.
    don = next(x for x in donors if x["donor_id"] == "D0076")
    add({"submitted_at": iso_local(dt.date(2026, 10, 11), 9, 30), "first_name": don["first_name"], "last_name": don["last_name"],
         "email": don["email"], "phone": "", "zip": don["zip"], "how_to_help": "Volunteer;Donate",
         "skills_free_text": "Photography, and I'm quick with data entry.",
         "availability_free_text": "A couple of hours a month, usually downtown at lunch.",
         "interests_free_text": "Partner places downtown. I already give monthly, so please don't send me extra donation emails.",
         "preferred_contact": "email", "ok_to_contact_for": "volunteer_asks;program_updates", "notes": "",
         "status": "contacted", "volunteer_id": "", "first_reply_on": "2026-10-14", "status_updated": "2026-10-14"},
        "donor", {"welcome": "2026-10-14", "agreement_sent": "2026-10-14", "signed": "2026-10-15", "photo": "yes",
                  "invite": "2026-10-15", "offered": "2026-10-20", "done": "2026-10-25", "checkin": "2026-10-27", "touches": 3})

    # One-off remote helpers who never joined the roster.
    add({"submitted_at": iso_local(dt.date(2026, 9, 3), 18, 20), "first_name": "Paloma", "last_name": "Ortiz",
         "email": "paloma.ortiz@example.org", "phone": phone(1), "zip": "78741", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Bilingual, English and Spanish. I translate for my job.",
         "availability_free_text": "Small things online when I have time.", "interests_free_text": "Spanish-language outreach.",
         "preferred_contact": "text", "ok_to_contact_for": "volunteer_asks;program_updates;event_invites", "notes": "",
         "status": "contacted", "volunteer_id": "", "first_reply_on": "2026-09-05", "status_updated": "2026-09-05"},
        "helper_flyer", {"welcome": "2026-09-05", "agreement_sent": "2026-09-05", "signed": "2026-09-06", "photo": "no_answer",
                         "invite": "2026-09-06", "offered": "2026-09-10", "done": "2026-09-24", "checkin": "", "touches": 2})
    add({"submitted_at": iso_local(dt.date(2026, 9, 9), 7, 55), "first_name": "Wes", "last_name": "Tran",
         "email": "wes.tran@example.com", "phone": "", "zip": "78753", "how_to_help": "Volunteer",
         "skills_free_text": "Spreadsheets and checking details.", "availability_free_text": "Weekday lunch hours, from my laptop.",
         "interests_free_text": "The GREATER app and partner businesses in my neighborhood.", "preferred_contact": "email",
         "ok_to_contact_for": "volunteer_asks;program_updates", "notes": "", "status": "contacted", "volunteer_id": "",
         "first_reply_on": "2026-09-11", "status_updated": "2026-09-11"},
        "helper_listings", {"welcome": "2026-09-11", "agreement_sent": "2026-09-11", "signed": "2026-09-12", "photo": "no",
                            "invite": "2026-09-12", "offered": "2026-09-15", "done": "2026-09-19", "checkin": "2026-09-22", "touches": 3})
    add({"submitted_at": iso_local(dt.date(2026, 11, 23), 12, 10), "first_name": "Iris", "last_name": "Mendoza",
         "email": "iris.mendoza@example.net", "phone": phone(1), "zip": "78758", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Research and fact-checking.", "availability_free_text": "About an hour a week, from home.",
         "interests_free_text": "Partner businesses and the app.", "preferred_contact": "email",
         "ok_to_contact_for": "volunteer_asks;program_updates;event_invites", "notes": "", "status": "contacted",
         "volunteer_id": "", "first_reply_on": "2026-11-24", "status_updated": "2026-11-24"},
        "helper_december", {"welcome": "2026-11-24", "agreement_sent": "2026-11-24", "signed": "2026-11-25", "photo": "yes",
                            "invite": "2026-11-25", "offered": "2026-12-01", "done": "2026-12-05", "checkin": "", "touches": 2})

    # Withdrawn.
    add({"submitted_at": iso_local(dt.date(2026, 9, 18), 16, 2), "first_name": "Theo", "last_name": "Wright",
         "email": "theo.wright@example.org", "phone": "", "zip": "78705", "how_to_help": "Volunteer",
         "skills_free_text": "Social media.", "availability_free_text": "Evenings.", "interests_free_text": "Anything with events.",
         "preferred_contact": "email", "ok_to_contact_for": "volunteer_asks", "notes": "Moved to Houston for work. Asked to be taken off the volunteer list.",
         "status": "withdrawn", "volunteer_id": "", "first_reply_on": "2026-09-25", "status_updated": "2026-10-02"}, "withdrawn_1")
    add({"submitted_at": iso_local(dt.date(2026, 10, 24), 11, 37), "first_name": "Celeste", "last_name": "Park",
         "email": "celeste.park@example.com", "phone": phone(1), "zip": "78664", "how_to_help": "Volunteer;Join the mailing list",
         "skills_free_text": "Front desk and greeting people.", "availability_free_text": "One weekend a month.",
         "interests_free_text": "Meetups in Round Rock.", "preferred_contact": "text", "ok_to_contact_for": "volunteer_asks;program_updates",
         "notes": "Found a volunteer role closer to home in Round Rock. Still wants program updates.",
         "status": "withdrawn", "volunteer_id": "", "first_reply_on": "2026-11-02", "status_updated": "2026-11-03"}, "withdrawn_2")

    # Ordinary signups fill the rest, spread over the window with a bump after Giving Tuesday.
    n_fill = 70 - len(out)
    span = (AS_OF - WINDOW_START).days
    days = sorted(WINDOW_START + dt.timedelta(days=R.randint(0, span)) for _ in range(n_fill - 4)) + \
        [dt.date(2026, 12, 2), dt.date(2026, 12, 2), dt.date(2026, 12, 3), dt.date(2026, 12, 9)]
    for i, day in enumerate(sorted(days)):
        row = ordinary(day, used_names)
        age = (AS_OF - day).days
        if age <= 6:
            replied = R.random() < 0.25
        elif age <= 20:
            replied = R.random() < 0.6
        else:
            replied = True
        if replied:
            lag = R.choice([1, 2, 2, 3, 4, 6, 9, 13, 18])
            reply = min(AS_OF, day + dt.timedelta(days=lag))
            row.update(status="contacted", volunteer_id="", first_reply_on=reply.isoformat(), status_updated=reply.isoformat())
        else:
            row.update(status="new", volunteer_id="", first_reply_on="", status_updated=day.isoformat())
        add(row, f"fill_{i + 1}")

    out.sort(key=lambda r: (r["submitted_at"][:16], r["_key"]))
    n = 0
    for r in out:
        if r["_key"] == "alex":
            r["signup_id"] = "SU-ALEX"
        else:
            n += 1
            r["signup_id"] = f"SU-{n:04d}"
    return out


# --------------------------------------------------------------------------- contributions, onboarding, activation

def build_completions(signups) -> list[dict]:
    """Remote or one-off tasks done outside the shift log. Shifts stay in core volunteer_shifts.csv."""
    ref = {r["_key"]: r["signup_id"] for r in signups}
    rows = [
        (ref["helper_flyer"], "OPP-107", "2026-09-24", 35, "Translated the October meetup flyer."),
        (ref["helper_listings"], "OPP-307", "2026-09-19", 30, "Checked 10 listings; 3 had old hours."),
        (ref["helper_listings"], "OPP-309", "2026-10-03", 25, "Checked 10 listings; 1 had old hours."),
        (ref["donor"], "OPP-308", "2026-10-25", 30, "Two storefront photos for a downtown partner."),
        (ref["alex"], "OPP-101", "2026-11-17", 35, "Proofread the December newsletter; caught a wrong date."),
        (ref["helper_december"], "OPP-302", "2026-12-05", 30, "Checked 10 listings; 2 had old hours."),
        (ref["donor"], "OPP-505", "2026-12-02", 30, "Entered six clinic suggestions."),
    ]
    rows.sort(key=lambda x: (x[2], x[0]))
    return [{"completion_id": f"TC-{i + 1:03d}", "person_ref": p, "opp_id": o, "completed_on": c, "minutes": m, "note": nt}
            for i, (p, o, c, m, nt) in enumerate(rows)]


def contributions_for(person, shifts_by_vol, completions_by_ref, as_of: dt.date) -> list[dt.date]:
    out = []
    vid = person.get("volunteer_id") or ""
    for s in shifts_by_vol.get(vid, []):
        if s["checked_in"] == "True" and d(s["date"]) <= as_of and d(s["date"]) >= person["signed_up"]:
            out.append(d(s["date"]))
    for c in completions_by_ref.get(person["person_ref"], []):
        if d(c["completed_on"]) <= as_of:
            out.append(d(c["completed_on"]))
    return sorted(out)


def activation_row(person, contribs: list[dt.date], as_of: dt.date) -> dict:
    st = person.get("status") or ""
    upd = person.get("status_updated")
    first = contribs[0] if contribs else None
    last = contribs[-1] if contribs else None
    if st in ("paused", "withdrawn") and upd and upd <= as_of:
        status = st
    elif not contribs:
        status = "never_activated"
    elif (as_of - last).days < ACTIVE_DAYS:
        status = "active"
    else:
        status = "inactive"
    return {"person_ref": person["person_ref"], "status": status, "signed_up": person["signed_up"].isoformat(),
            "first_task_on": ds(first), "last_contribution_on": ds(last),
            "days_to_first_task": (first - person["signed_up"]).days if first else "",
            "contributions_90d": sum(1 for c in contribs if (as_of - c).days < 90)}


def stuck(row: dict, as_of: dt.date, paused_since: dt.date | None) -> tuple[str, str, str]:
    """The first onboarding step not done yet, how long they've waited there, and a short note."""
    if paused_since and paused_since <= as_of:
        n = (as_of - paused_since).days
        return "paused", str(n), f"Paused at their request {n} days ago; no asks until they're ready"
    prev = d(row["signed_up"])
    for step in STEPS:
        val = row[STEP_COL[step]]
        if not val:
            if step == "agreement_signed" and row["agreement_sent_on"]:
                prev = d(row["agreement_sent_on"])
            n = (as_of - prev).days
            note = {
                "welcome_reply": f"No reply to the signup yet ({n} days)",
                "agreement_signed": (f"Volunteer agreement unsigned for {n} days" if row["agreement_sent_on"]
                                     else f"Volunteer agreement never sent ({n} days since the last step)"),
                "workspace_invite": f"Agreement signed {n} days ago; workspace invite not sent",
                "first_task_offered": f"No first task offered ({n} days since the last step)",
                "first_task_done": f"First task offered {n} days ago and not done yet",
                "checkin": f"First task done {n} days ago; no check-in yet",
            }[step]
            return step, str(n), note
        prev = d(val)
    return "", "", "All steps done"


def build_people(signups, core_vols):
    linked_vids = {r["volunteer_id"] for r in signups if r["volunteer_id"]}
    people = []
    for r in signups:
        people.append({"person_ref": r["signup_id"], "signed_up": d(r["submitted_at"][:10]), "volunteer_id": r["volunteer_id"],
                       "status": r["status"], "status_updated": d(r["status_updated"]), "_signup": r})
    for v in core_vols:
        if v["status"] == "new" and v["volunteer_id"] not in linked_vids:
            people.append({"person_ref": v["volunteer_id"], "signed_up": d(v["joined"]), "volunteer_id": v["volunteer_id"],
                           "status": "", "status_updated": None, "_signup": None})
    return people


def plan_onboarding(people, shifts_by_vol, completions_by_ref, signups):
    """Dates for each onboarding step, as of AS_OF. Planted rows use their fixed dates."""
    rows = []
    invite_gap_done = False
    for p in people:
        su = p["_signup"]
        if su and su["status"] == "withdrawn":
            continue
        contribs = contributions_for(p, shifts_by_vol, completions_by_ref, AS_OF)
        first_done = contribs[0] if contribs else None
        o = dict(su["_onb"]) if su else {}
        row = {"person_ref": p["person_ref"], "signed_up": p["signed_up"].isoformat()}
        if su and "agreement_sent" in o:  # fully planted
            row.update(welcome_reply_on=o["welcome"], agreement_sent_on=o["agreement_sent"], agreement_signed_on=o["signed"],
                       photo_permission=o["photo"], workspace_invite_on=o["invite"], first_task_offered_on=o["offered"],
                       first_task_done_on=o["done"], checkin_on=o["checkin"], lead_touches=o["touches"])
        elif su and su["_key"] == "alex":
            row.update(welcome_reply_on=o["welcome"], agreement_sent_on="", agreement_signed_on="", photo_permission="not_asked",
                       workspace_invite_on="", first_task_offered_on=o["offered"], first_task_done_on=o["done"],
                       checkin_on=o["checkin"], lead_touches=o["touches"])
        else:
            if su:
                welcome = d(su["first_reply_on"]) if su["first_reply_on"] else None
            else:
                welcome = p["signed_up"] + dt.timedelta(days=R.randint(0, 3))
            cap = first_done or AS_OF  # nothing in onboarding happens after the first task it leads to
            row.update(welcome_reply_on="", agreement_sent_on="", agreement_signed_on="", photo_permission="not_asked",
                       workspace_invite_on="", first_task_offered_on="", first_task_done_on="", checkin_on="", lead_touches=0)
            touches = 0
            if welcome and welcome <= AS_OF:
                welcome = min(welcome, cap)
                row["welcome_reply_on"] = welcome.isoformat()
                row["agreement_sent_on"] = welcome.isoformat()
                touches += 1
                placed = bool(p["volunteer_id"])
                if placed or first_done or R.random() < 0.55:
                    signed = welcome + dt.timedelta(days=R.randint(0, 2) if placed else R.randint(1, 6))
                    if su and su["volunteer_id"]:
                        signed = min(signed, d(su["status_updated"]))
                    signed = min(signed, cap)
                    if signed <= AS_OF:
                        row["agreement_signed_on"] = signed.isoformat()
                        row["photo_permission"] = R.choices(["yes", "no", "no_answer"], weights=[50, 35, 15])[0]
                        gap_case = (not invite_gap_done and su and su["status"] == "contacted" and signed >= dt.date(2026, 11, 1)
                                    and not first_done)
                        if gap_case:
                            invite_gap_done = True
                            row["_invite_gap"] = True
                        else:
                            row["workspace_invite_on"] = signed.isoformat()
                        if R.random() < 0.4:
                            touches += 1  # someone chased the agreement by hand
                        if first_done:
                            offered = max(signed, first_done - dt.timedelta(days=R.randint(1, 6)))
                            row["first_task_offered_on"] = offered.isoformat()
                            row["first_task_done_on"] = first_done.isoformat()
                            touches += 1
                            ck = first_done + dt.timedelta(days=R.randint(1, 4))
                            if R.random() < 0.55 and ck <= AS_OF:
                                row["checkin_on"] = ck.isoformat()
                                touches += 1
                        elif not gap_case and (placed or R.random() < 0.45):
                            vid = p["volunteer_id"]
                            noshow = [d(s["date"]) for s in shifts_by_vol.get(vid, []) if s["checked_in"] != "True"]
                            if noshow:
                                offered = max(signed, noshow[0] - dt.timedelta(days=R.randint(2, 5)))
                            else:
                                offered = signed + dt.timedelta(days=R.randint(2, 10))
                            if offered <= AS_OF and (placed or R.random() < 0.8):
                                row["first_task_offered_on"] = offered.isoformat()
                                touches += 1
                    elif R.random() < 0.5:
                        touches += 1
            if first_done and not row["first_task_done_on"]:
                row["first_task_done_on"] = first_done.isoformat()
            row["lead_touches"] = touches
        paused_since = p["status_updated"] if (su and su["status"] == "paused") else None
        row["stuck_at"], row["stuck_for_days"], row["stuck_note"] = stuck(row, AS_OF, paused_since)
        row.pop("_invite_gap", None)
        rows.append(row)
    return rows


# --------------------------------------------------------------------------- static documents

ONBOARDING_STEPS = {
    "about": "The onboarding flow from QWELL's December 7 team call, written as a starting point. Teams may change it. "
             "owner_role ops_lead is the General Operations Lead named in the team's brief; team.json does not list that role "
             "separately, and volunteer tasks sit with the CEO in tasks.csv today.",
    "steps": [
        {
            "step_id": "welcome_reply", "order": 1, "title": "Welcome and intake reply", "optional": False,
            "target": "within 2 days of the signup", "owner_role": "ops_lead",
            "can_be_automated": ["Acknowledge the signup the same day in the language the person wrote in",
                                 "Summarize skills, availability and interests from the free text for the lead",
                                 "Ask one or two follow-up questions when the form is vague"],
            "needs_a_person": ["Anything that sounds like a crisis, a complaint or a business partnership",
                               "Accessibility requests that need a promise about a site",
                               "Approving the first version of each message template"],
            "draft_message": "Hi {first_name}, thank you for offering to help QWELL. You said you're good at {skill} and free {availability}. "
                             "We'll send you a short volunteer agreement next, then a first task that fits. If anything in your plans changes, just reply here.",
            "minimum_data": ["first name", "one contact route (email or phone)", "how they want to help",
                             "skills, availability and interests in their own words", "contact purposes they agreed to"],
            "do_not_collect": ["gender identity or sexual orientation", "health conditions beyond an accommodation the person chooses to share",
                               "immigration status", "date of birth (ask only 'are you 18 or older?')",
                               "anything from the wellbeing survey or the GREATER app"],
        },
        {
            "step_id": "agreement_signed", "order": 2, "title": "Volunteer agreement and NDA, e-signed", "optional": False,
            "target": "signed within 7 days of being sent", "owner_role": "ops_lead",
            "can_be_automated": ["Send the agreement link with the welcome", "One friendly reminder after 5 days",
                                 "Record the signed date"],
            "needs_a_person": ["Questions about what the NDA covers", "A request for the agreement in another language",
                               "Deciding what happens when someone won't sign"],
            "draft_message": "Here's our volunteer agreement. It takes about five minutes and covers how we keep community information private. "
                             "Sign it whenever you're ready, and we'll send your workspace invite right after.",
            "minimum_data": ["legal name as signed", "signed date", "agreement version"],
            "do_not_collect": ["Social Security number", "government ID scans", "home address unless a task needs it"],
        },
        {
            "step_id": "photo_permission", "order": 3, "title": "Headshot or permission to post", "optional": True,
            "target": "asked once, with the agreement", "owner_role": "CMO",
            "can_be_automated": ["Ask once with a clear 'no thanks' option", "Record yes, no or no answer",
                                 "Never ask again after a no"],
            "needs_a_person": ["Choosing which photos are posted", "Removing a photo when someone changes their mind"],
            "draft_message": "Optional: would you like to send a headshot for our volunteer page, or let us post event photos that include you? "
                             "No is a perfectly good answer, and it won't change anything about your volunteering.",
            "minimum_data": ["yes, no or no answer", "the photo itself if they send one"],
            "do_not_collect": ["photos taken without asking", "names or tags of other people in a photo"],
        },
        {
            "step_id": "workspace_invite", "order": 4, "title": "Community workspace invite, sent automatically", "optional": False,
            "target": "the same day the agreement is signed", "owner_role": "CTO",
            "can_be_automated": ["Send the invite as soon as the agreement is signed",
                                 "Alert the CTO when an invite fails or bounces"],
            "needs_a_person": ["Access to anything beyond the general volunteer channels",
                               "Removing access when someone withdraws"],
            "draft_message": "You're in! Here's your invite to the QWELL volunteer workspace. Say hi in the welcome channel when you have a minute.",
            "minimum_data": ["the contact route used for the invite", "invite sent date"],
            "do_not_collect": ["passwords", "the person's other accounts or social profiles"],
        },
        {
            "step_id": "first_task_offered", "order": 5, "title": "First task offered", "optional": False,
            "target": "within 7 days of the signup", "owner_role": "ops_lead",
            "can_be_automated": ["Match open opportunities to skills, availability, language and remote needs",
                                 "Explain the fit in one sentence", "Hold the offer for a person to approve until the templates are trusted"],
            "needs_a_person": ["Tasks with a vulnerable group or private information", "Accommodations",
                               "Anyone who paused or asked for fewer messages"],
            "draft_message": "We have a first task that fits what you told us: {task_title}. It takes about {minutes} minutes and {schedule}. "
                             "Want it? If the timing's wrong, just say so and we'll find another.",
            "minimum_data": ["opportunity id", "offered date", "accepted or declined"],
            "do_not_collect": ["reasons for declining beyond what the person volunteers"],
        },
        {
            "step_id": "checkin", "order": 6, "title": "Check-in after the first task", "optional": False,
            "target": "within 3 days of the first task", "owner_role": "ops_lead",
            "can_be_automated": ["Thank the person for the specific thing they did", "Ask how it went in one question",
                                 "Suggest a next step that fits their current availability"],
            "needs_a_person": ["A bad experience at a site", "A request for more responsibility",
                               "Anything about the person's wellbeing"],
            "draft_message": "Thank you for {what_they_did}. It made a real difference to {who_it_helped}. How did it go? "
                             "When you're ready for another, we have {next_task_title} (about {minutes} minutes).",
            "minimum_data": ["check-in date", "how it went, in their words", "updated availability if they share it"],
            "do_not_collect": ["survey-style wellbeing questions", "ratings of other volunteers"],
        },
    ],
}

PROGRAM_NOTES = """# Program notes for volunteer matching

These notes describe what each QWELL program needs from volunteers this winter, what a good first assignment looks like and how QWELL would word the ask. They are invented for the Impact Lab and draw on `../team.json`, `../../../CONTEXT.md` and `../../../brand/BRAND.md`. Opportunity ids refer to `opportunities.csv`.

QWELL's voice, in short: talk to one person, use "you", keep sentences short, say what happens next and thank people plainly. Never guilt anyone, and never hint that QWELL knows who someone is or where they've been.

## P1 Community meetups (owner: CEO)

Members host small anonymous meetups at public places such as cafés. The January calendar needs posting, and each meetup needs one person to set up and one to greet.

- Current needs: greeters for the December 16 East Austin meetup (OPP-102), setup in January (OPP-104), a Spanish version of the flyer (OPP-105), venue accessibility checks (OPP-103), and short newsletter pieces (OPP-106, OPP-108).
- A good first assignment: a 30-minute remote task such as the flyer translation or the venue check, or greeting at a meetup alongside someone who has done it before.
- Voice cues: "Would you welcome people at the door?" works better than "We need volunteers." Say how long it takes and who they'll be with. Meetups are anonymous, so never ask a volunteer to collect attendees' names.

## P2 Wellbeing research (owner: CTO)

The anonymous study QWELL has run since 2018, now inside the GREATER app. Volunteers help with wording and testing. They never see anyone's survey answers.

- Current needs: proofreading the survey invitation (OPP-201), reading the research FAQ (OPP-203), and testing draft quest wording on a phone (OPP-202).
- A good first assignment: the 15-minute FAQ read. It needs no training and no access to data.
- Voice cues: say plainly that the task involves wording only. "You only see the invitation, never anyone's answers." Don't ask volunteers to share their own answers or whether they took the survey.

## P3 Partner rewards (owner: CRO)

Local businesses offer rewards for points earned in the app. The directory has to stay accurate, and partners need counter signs and photos.

- Current needs: weekly listing checks (OPP-302, OPP-306), reward stock data entry (OPP-304), storefront photos (OPP-301), sign drop-offs (OPP-303) and a Spanish partner one-pager (OPP-305).
- A good first assignment: one batch of 10 listing checks. It takes about 30 minutes from home, and the result is easy to review.
- Voice cues: "Could you compare 10 listings with each business's own website?" Photos show storefronts only, with no people in the shot. A business that writes in asking to partner goes to the CRO, not the volunteer queue.

## P4 Volunteer days (owner: CEO)

Monthly service days with partner nonprofits. The next is the food bank shift on Saturday, December 19, and table hosts are still missing.

- Current needs: table hosts (OPP-401), welcome table setup (OPP-402), photos of people who agree (OPP-405), a January sign-up sheet (OPP-403) and a driver for January supplies (OPP-404).
- A good first assignment: the 45-minute setup slot on December 19, or the sign-up sheet for someone who can't come in person.
- Voice cues: name the date, the hours and the place in the first sentence. Offer to pair a first-timer with someone experienced. Say whether the site is step-free when you know, and say so plainly when you don't.

## P5 Resource navigation (owner: CEO)

Helping people find affirming care, housing and legal help. The resource guide needs regular checks because clinics change their fees and hours.

- Current needs: sliding-scale checks for five clinics (OPP-501), housing listing updates (OPP-502), a Spanish introduction for the guide (OPP-503), a legal-help page proofread (OPP-504) and weekly entry of clinic suggestions (OPP-505).
- A good first assignment: the 15-minute legal-help proofread or one batch of clinic checks.
- Voice cues: "Could you check five clinic websites and note whether they still list sliding-scale fees?" Volunteers check public listings only. They don't contact clinics as patients or handle anyone's personal request for help; those go to a lead.
"""


# --------------------------------------------------------------------------- digest

def compute_week(signups, onboarding, completions, shifts_by_vol, people, start: dt.date, end: dt.date) -> dict:
    def inweek(s):
        return bool(s) and start <= d(s) <= end
    first_done = [o for o in onboarding if inweek(o["first_task_done_on"])]
    cbr = _cbr(completions)
    contribs = sum(1 for p in people for c in contributions_for(p, shifts_by_vol, cbr, end) if start <= c <= end)
    return {
        "new_signups": sum(1 for r in signups if inweek(r["submitted_at"][:10])),
        "first_replies": sum(1 for r in signups if inweek(r["first_reply_on"])),
        "agreements_signed": sum(1 for o in onboarding if inweek(o["agreement_signed_on"])),
        "first_tasks_offered": sum(1 for o in onboarding if inweek(o["first_task_offered_on"])),
        "first_tasks_done": len(first_done),
        "first_tasks_done_refs": sorted(o["person_ref"] for o in first_done),
        "contributions": contribs,
    }


def _cbr(completions):
    out = {}
    for c in completions:
        out.setdefault(c["person_ref"], []).append(c)
    return out


def build_digest(signups, people, onboarding, completions, shifts_by_vol, opps) -> tuple[str, dict]:
    D = DIGEST_AS_OF
    cbr = _cbr(completions)
    pop = [p for p in people if p["signed_up"] <= D and (p["_signup"] is None or d(p["_signup"]["submitted_at"][:10]) <= D)]
    act = {p["person_ref"]: activation_row(p, contributions_for(p, shifts_by_vol, cbr, D), D) for p in pop}
    counts = {k: sum(1 for a in act.values() if a["status"] == k) for k in ("active", "inactive", "never_activated", "paused", "withdrawn")}
    su_pop = [p for p in pop if p["_signup"]]
    onb = {o["person_ref"]: o for o in onboarding}

    def seen(val):
        return bool(val) and d(val) <= D

    never = [p for p in pop if act[p["person_ref"]]["status"] == "never_activated"]
    no_reply = [p for p in never if not seen(onb.get(p["person_ref"], {}).get("welcome_reply_on", ""))]
    offered_not_done = [p for p in never if seen(onb.get(p["person_ref"], {}).get("first_task_offered_on", ""))]
    replied_no_offer = [p for p in never if p not in no_reply and p not in offered_not_done]
    oldest = min(no_reply, key=lambda p: p["signed_up"]) if no_reply else None
    waiting_21 = [p for p in no_reply if p["_signup"] and (D - p["signed_up"]).days > 21]
    unsigned_10 = [p for p in pop if (o := onb.get(p["person_ref"])) and seen(o["agreement_sent_on"]) and not seen(o["agreement_signed_on"])
                   and (D - d(o["agreement_sent_on"])).days > 10 and act[p["person_ref"]]["status"] == "never_activated"]
    week_start = D - dt.timedelta(days=6)
    wk = compute_week([p["_signup"] for p in su_pop], [o for o in onboarding], completions, shifts_by_vol, pop, week_start, D)

    key = {r["_key"]: r for r in signups}
    biz, acc, spa = key["business"], key["accessibility"], key["spanish"]
    dup1, dup2, paused, alex = key["dup_first"], key["dup_second"], key["paused"], key["alex"]
    acc_onb = onb[acc["signup_id"]]
    acc_wait = (D - d(acc_onb["workspace_invite_on"])).days
    remote_fit = [o for o in opps if o["remote_ok"] and o["minutes_needed"] <= 30 and d(o["posted_on"]) <= D
                  and not (o["closed_on"] and d(o["closed_on"]) <= D) and ("data entry" in o["skills"] or "research" in o["skills"])]
    remote_ids = ", ".join(o["opp_id"] for o in remote_fit[:3])
    done_names = []
    for ref in wk["first_tasks_done_refs"]:
        su = next((r for r in signups if r["signup_id"] == ref), None)
        done_names.append(f"{su['first_name']} ({ref})" if su else ref)

    counts_out = {"as_of": D.isoformat(), "people": len(pop), "website_signups": len(su_pop),
                  "joined_another_way": len(pop) - len(su_pop), **counts,
                  "never_no_reply": len(no_reply), "never_replied_no_offer": len(replied_no_offer),
                  "never_offered_not_done": len(offered_not_done), "no_reply_over_21_days": len(waiting_21),
                  "agreements_unsigned_over_10_days": len(unsigned_10),
                  "week": {k: v for k, v in wk.items() if k != "first_tasks_done_refs"}}

    lines = [
        "# Monday digest for the Executive Director (example of the format)",
        "",
        "**This is an example of the format, not the answer to Track 1.** It shows one way a Monday digest could look. "
        "It was built from this pack's data as it stood at the end of Sunday, November 15, 2026, for the digest dated Monday, November 16. "
        "Teams design their own digest: what goes in it, how it is produced and what the director is asked to decide. "
        "The counts follow the rules in `../README.md` and match `activation_status.csv` logic applied to November 15 "
        "(the mock API gives the same numbers at `GET /org/activation?as_of=2026-11-15`).",
        "",
        "## People as of Sunday, November 15",
        "",
        f"- In the volunteer pipeline: {len(pop)} ({len(su_pop)} website signups and {len(pop) - len(su_pop)} volunteers who joined another way)",
        f"- Active: {counts['active']}",
        f"- Inactive: {counts['inactive']}",
        f"- Never activated: {counts['never_activated']}",
        f"- Paused: {counts['paused']}",
        f"- Withdrawn: {counts['withdrawn']}",
        "",
        f"Of the {counts['never_activated']} never activated:",
        "",
        f"- No reply from QWELL yet: {len(no_reply)}" + (f" (the oldest has waited {(D - oldest['signed_up']).days} days, since {nice(oldest['signed_up'])})" if oldest else ""),
        f"- Replied to, no first task offered: {len(replied_no_offer)}",
        f"- Offered a first task, not done yet: {len(offered_not_done)}",
        "",
        f"## Last week, Monday {nice(week_start)} to Sunday {nice(D)}",
        "",
        f"- New website signups: {wk['new_signups']}",
        f"- First replies sent: {wk['first_replies']}",
        f"- Volunteer agreements signed: {wk['agreements_signed']}",
        f"- First tasks offered: {wk['first_tasks_offered']}",
        f"- First tasks completed: {wk['first_tasks_done']}" + (f" ({', '.join(done_names)})" if done_names else ""),
        f"- Contributions logged (checked-in shifts and remote tasks): {wk['contributions']}",
        f"- Alex ({alex['signup_id']}) was offered the December newsletter proofread (OPP-101) on November 10, the first reply they got. It's due November 18.",
        "",
        "## Needs you this week",
        "",
        f"1. {biz['signup_id']} is a business, not a volunteer. {biz['first_name']} at {biz['skills_free_text'][len('I own '):].split(', a ')[0]} asked on {nice(d(biz['submitted_at'][:10]))} about offering members a discount. "
        "Nobody has replied. Hand it to the CRO and take it out of the volunteer count.",
        f"2. {acc['signup_id']} ({acc['first_name']}) asked on {nice(d(acc['submitted_at'][:10]))} for a step-free site with a seated task, or remote work. "
        f"The agreement was signed on {nice(d(acc_onb['agreement_signed_on']))}, and no task has been offered in {acc_wait} days. Remote tasks that fit today: {remote_ids}.",
        f"3. {spa['signup_id']} ({spa['first_name']}) wrote in Spanish. Our reply on {nice(d(spa['first_reply_on']))} went out in English, and the agreement is unsigned. A Spanish-speaking volunteer or lead should reply.",
        f"4. {dup1['signup_id']} and {dup2['signup_id']} are the same person ({dup1['first_name']}, {nice(d(dup1['submitted_at'][:10]))} and {nice(d(dup2['submitted_at'][:10]))}). Neither got a reply. Merge them and reply once.",
        f"5. {len(waiting_21)} website signups have waited more than 21 days with no reply at all. {len(unsigned_10)} people have had the agreement for more than 10 days without signing.",
        "",
        "For your information, no action needed: "
        f"{paused['signup_id']} ({paused['first_name']}) asked on {nice(d(paused['status_updated']))} to wait until January. Nothing goes to them before then.",
        "",
        "## Next actions",
        "",
        f"- ops_lead: reply to the {len(no_reply)} people with no reply, oldest first, and merge the duplicate before replying.",
        f"- ops_lead: offer {acc['first_name']} a remote task this week and confirm whether the December 19 site is step-free.",
        f"- CRO: reply to {biz['first_name']} about partnering.",
        "- CEO: find a Spanish-speaking reviewer for replies to Spanish-language signups.",
        "- CMO: confirm Alex's proofread is back by November 18 and thank them for the specific edits.",
        "",
    ]
    return "\n".join(lines), counts_out


# --------------------------------------------------------------------------- build

def build(data_dir: Path) -> dict:
    global R
    R = random.Random(20261214 + OFFSET)  # reset so build() is repeatable inside one process
    USED_PHONES.clear()
    USED_PHONES.add("512-555-0142")
    out = data_dir / REL
    core_vols = read_csv(data_dir / "org-ops" / "volunteers.csv")
    shifts = read_csv(data_dir / "org-ops" / "volunteer_shifts.csv")
    donors = read_csv(data_dir / "fundraising" / "donors.csv")
    businesses = read_csv(data_dir / "shared" / "businesses.csv")
    shifts_by_vol: dict[str, list] = {}
    for s in shifts:
        shifts_by_vol.setdefault(s["volunteer_id"], []).append(s)
    for v in shifts_by_vol.values():
        v.sort(key=lambda s: (s["date"], s["shift_id"]))

    opps = build_opportunities()
    signups = build_signups(core_vols, donors, businesses)
    completions = build_completions(signups)
    cbr = _cbr(completions)
    people = build_people(signups, core_vols)
    activation = [activation_row(p, contributions_for(p, shifts_by_vol, cbr, AS_OF), AS_OF) for p in people]
    onboarding = plan_onboarding(people, shifts_by_vol, cbr, signups)
    digest, digest_counts = build_digest(signups, people, onboarding, completions, shifts_by_vol, opps)

    # Baseline: planning estimates (unverified) plus measures computed from the data.
    by_ref = {a["person_ref"]: a for a in activation}
    with_first = [a for a in activation if a["first_task_on"]]
    eligible = [a for a in activation if a["status"] != "withdrawn" and (AS_OF - d(a["signed_up"])).days >= 7]
    within7 = [a for a in eligible if a["days_to_first_task"] != "" and a["days_to_first_task"] <= 7]
    contributors = [a for a in activation if a["first_task_on"]]
    all_counts = {}
    for p in people:
        all_counts[p["person_ref"]] = len(contributions_for(p, shifts_by_vol, cbr, AS_OF))
    repeat = [r for r, n in all_counts.items() if n >= 2]
    onb_by = {o["person_ref"]: o for o in onboarding}
    unassigned = [r for r in signups if r["status"] in ("new", "contacted") and not onb_by.get(r["signup_id"], {}).get("first_task_offered_on")]
    touches = sum(int(o["lead_touches"]) for o in onboarding)
    baseline = {
        "label": "Planning estimates are unverified. QWELL has not timed this work; measure it in the January pilot. "
                 "Values under computed_from_data come from the files in this folder as of the end of 2026-12-13.",
        "as_of": AS_OF.isoformat(),
        "estimates_unverified": {
            "minutes_per_signup_by_hand": {"value": 25, "unit": "minutes",
                                           "covers": "read the form, write a welcome, send the agreement and chase it, find a first task, check in afterwards",
                                           "basis": "planning guess, not measured"},
            "leadership_minutes_per_10_signups": {"value": 150, "unit": "minutes",
                                                  "covers": "the minutes above for 10 signups, minus routine steps a volunteer could take, plus judgment calls (accommodations, partnerships, duplicates)",
                                                  "basis": "planning guess, not measured"},
        },
        "computed_from_data": {
            "median_days_to_first_task": statistics.median(a["days_to_first_task"] for a in with_first),
            "people_with_a_first_task": len(with_first),
            "people_in_activation_status": len(activation),
            "status_counts": {k: sum(1 for a in activation if a["status"] == k) for k in ("active", "inactive", "never_activated", "paused", "withdrawn")},
        },
        "january_measures": [
            {"measure": "Share completing a first task within seven days",
             "definition": "people who signed up at least 7 days before the as-of date (withdrawn excluded) whose first contribution came within 7 days of signing up",
             "value_in_this_data": {"numerator": len(within7), "denominator": len(eligible), "share": round(len(within7) / len(eligible), 3)}},
            {"measure": "Repeat contributions",
             "definition": "people with 2 or more contributions, out of people with at least 1",
             "value_in_this_data": {"numerator": len(repeat), "denominator": len(contributors), "share": round(len(repeat) / len(contributors), 3)}},
            {"measure": "Unassigned signups",
             "definition": "website signups with status new or contacted that have not been offered a first task",
             "value_in_this_data": {"count": len(unassigned), "of_signups": len(signups)}},
            {"measure": "How often the lead had to intervene",
             "definition": "sum of lead_touches in onboarding_status.csv: replies, reminders, task offers and check-ins a lead did by hand",
             "value_in_this_data": {"lead_touches": touches, "people": len(onboarding), "per_person": round(touches / len(onboarding), 2)}},
            {"measure": "Time to first useful action",
             "definition": "days from signup to the first reply (welcome_reply_on in onboarding_status.csv), for website signups that got one",
             "value_in_this_data": {"median_days": statistics.median(
                 (d(r["first_reply_on"]) - d(r["submitted_at"][:10])).days for r in signups if r["first_reply_on"])}},
            {"measure": "Leadership minutes per ten signups",
             "definition": "minutes leads spend per 10 website signups, timed during the pilot",
             "value_in_this_data": None,
             "note": "Not in the data. Use the unverified estimate above until it is measured."},
        ],
    }
    _ = by_ref

    write_csv(out / "signups.csv", signups, SIGNUP_FIELDS)
    write_csv(out / "activation_status.csv", activation, ACT_FIELDS)
    write_csv(out / "task_completions.csv", completions, ["completion_id", "person_ref", "opp_id", "completed_on", "minutes", "note"])
    write_csv(out / "opportunities.csv", opps, OPP_FIELDS)
    write_json(out / "onboarding_steps.json", ONBOARDING_STEPS)
    write_csv(out / "onboarding_status.csv", onboarding, ONB_FIELDS)
    write_text(out / "program_notes.md", PROGRAM_NOTES)
    write_text(out / "examples" / "weekly-digest-sample.md", digest)
    write_json(out / "examples" / "weekly-digest-sample.counts.json", digest_counts)
    write_json(out / "baseline.json", baseline)
    return {"signups": len(signups), "activation_rows": len(activation), "opportunities": len(opps),
            "open_opportunities": sum(1 for o in opps if o["status"] == "open"), "onboarding_rows": len(onboarding),
            "task_completions": len(completions)}


if __name__ == "__main__":
    print(build(Path(__file__).resolve().parents[2] / "data"))
