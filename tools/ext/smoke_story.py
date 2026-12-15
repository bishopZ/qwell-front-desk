"""Smoke test for the story extension: clock, story filtering, contact preferences, outbox, test inbox.

    python tools/ext/_try.py story --smoke tools/ext/smoke_story.py

It resets the clock and the outbox before and after, so other smoke tests see the default clock.
"""
from __future__ import annotations

import csv
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
ALEX = "alex.reyes@example.net"


def smoke(call, base) -> list[str]:
    fails: list[str] = []

    def expect(method, path, body, status, why):
        st, payload = call(base, method, path, body)
        if st != status:
            fails.append(f"{method} {path} -> {st} (wanted {status}): {why}; got {str(payload)[:160]}")
        return payload if isinstance(payload, dict) else {}

    with (DATA / "fundraising" / "do_not_contact.csv").open(encoding="utf-8") as f:
        dnc_email = next(r["email"] for r in csv.DictReader(f) if r["entity_type"] == "donor")

    try:
        # Clock at the start: only the 8:40 signup is visible.
        start = expect("POST", "/clock/reset", {}, 200, "reset the clock")["now"]
        expect("POST", "/outbox/reset", {}, 200, "reset the outbox")
        c = expect("GET", "/clock", None, 200, "read the clock")
        if c.get("now") != start or start != "2026-11-02T09:00:00-06:00":
            fails.append(f"clock should start at 2026-11-02T09:00:00-06:00, got {c.get('now')}")
        s = expect("GET", "/story/alex", None, 200, "story at the start")
        if [e["event_id"] for e in s.get("events", [])] != ["AX-01"]:
            fails.append(f"at the start only AX-01 (the signup) should be visible, got {[e['event_id'] for e in s.get('events', [])]}")
        expect("GET", "/story/alex/events/AX-02", None, 404, "a future event must not be visible")
        expect("GET", "/story/alex/events/AX-99", None, 404, "unknown event id")
        inbox = expect("GET", "/test-inbox", None, 200, "test inbox at the start")
        if [m["message_id"] for m in inbox.get("messages", [])] != ["AX-01"]:
            fails.append("test inbox at the start should hold only the signup")
        p = expect("GET", f"/contact-preferences?email={ALEX}", None, 200, "Alex's preferences at the start")
        prefs = {x["purpose"]: x["status"] for x in (p.get("entities") or [{}])[0].get("preferences", [])}
        if prefs.get("fundraising_appeals") != "no_record" or prefs.get("program_updates") != "opted_in":
            fails.append(f"at the start Alex has no appeals record and program updates on, got {prefs}")

        # Bad clock moves.
        expect("POST", "/clock/advance", {"days": -1}, 400, "negative days")
        expect("POST", "/clock/advance", {}, 400, "empty body")
        expect("POST", "/clock/advance", {"to": "not a time"}, 400, "bad time")

        # Past the pause (12-08) but before the survey mention (12-10).
        a = expect("POST", "/clock/advance", {"to": "2026-12-09T09:00:00-06:00"}, 200, "advance to Dec 9")
        if a.get("now") != "2026-12-09T09:00:00-06:00" or not any(e["event_id"] == "AX-14" for e in a.get("story_events_now_visible", [])):
            fails.append(f"advance should report AX-14 (the pause) as newly visible, got {a}")
        expect("POST", "/clock/advance", {"to": "2026-11-01T00:00:00-06:00"}, 409, "the clock never moves backwards")
        if expect("GET", "/clock", None, 200, "clock after a refused move").get("now") != "2026-12-09T09:00:00-06:00":
            fails.append("a refused backwards move changed the clock")
        ids = [e["event_id"] for e in expect("GET", "/story/alex", None, 200, "story on Dec 9").get("events", [])]
        if "AX-14" not in ids or "AX-15" in ids:
            fails.append(f"on Dec 9 the pause (AX-14) is visible and the Dec 10 survey mention (AX-15) is not, got {ids}")
        prof = expect("GET", "/story/alex/profile", None, 200, "profile on Dec 9")
        st = prof.get("state", {})
        if st.get("volunteer", {}).get("availability", {}).get("minutes_per_week") != 15:
            fails.append("profile on Dec 9 should show 15 minutes a week")
        if st.get("contact", {}).get("preferences", {}).get("fundraising_appeals", {}).get("status") != "paused":
            fails.append("profile on Dec 9 should show appeals paused")
        if "survey" in str(st).lower():
            fails.append("profile state must say nothing about the survey")

        # Outbox: suppression by purpose, do-not-contact, validation.
        msg = {"to": ALEX, "channel": "email", "subject": "From QWELL", "body": "Hi Alex. Reply STOP to opt out. QWELL"}
        r = expect("POST", "/outbox", {**msg, "purpose": "fundraising_appeals"}, 409, "Alex paused appeals")
        if r.get("suppressed") is not True:
            fails.append(f"a paused purpose should answer suppressed: true, got {r}")
        r = expect("POST", "/outbox", {**msg, "purpose": "program_updates"}, 201, "Alex still wants program updates")
        if r.get("status") != "recorded_not_sent" or r.get("id") != "OB-0001" or r.get("at") != "2026-12-09T09:00:00-06:00":
            fails.append(f"outbox item should be OB-0001, recorded_not_sent, at the clock time, got {r}")
        r = expect("POST", "/outbox", {**msg, "to": dnc_email, "purpose": "program_updates"}, 409, "do-not-contact donor")
        if r.get("reason") != "do_not_contact":
            fails.append(f"do-not-contact should be the reason, got {r.get('reason')}")
        expect("POST", "/outbox", {**msg, "purpose": "raffle_blast"}, 400, "unknown purpose")
        expect("POST", "/outbox", {"to": ALEX, "channel": "email", "purpose": "program_updates", "subject": "x"}, 400, "missing body")
        expect("POST", "/outbox", {**msg, "to": "someone@gmail.com", "purpose": "program_updates"}, 400, "real-looking address")
        expect("POST", "/outbox", {**msg, "purpose": "direct_reply"}, 400, "direct_reply needs related_id")
        expect("POST", "/outbox", {**msg, "purpose": "direct_reply", "related_id": "AX-14"}, 201, "a reply to Alex's own email is allowed")
        expect("POST", "/outbox", {"to": "512-555-0142", "channel": "sms", "purpose": "fundraising_appeals", "body": "QWELL: reply STOP to opt out"},
               409, "the pause covers texts too")
        ob = expect("GET", "/outbox", None, 200, "list the outbox")
        if ob.get("count") != 2 or len(ob.get("suppressed", [])) != 3:
            fails.append(f"outbox should hold 2 items and 3 suppressed attempts, got {ob.get('count')} and {len(ob.get('suppressed', []))}")
        expect("GET", "/outbox/OB-0001", None, 200, "read one item")
        expect("GET", "/outbox/OB-9999", None, 404, "unknown outbox id")

        # Contact preferences lookups.
        expect("GET", "/contact-preferences", None, 400, "no email or id")
        expect("GET", "/contact-preferences?email=nobody@example.org", None, 404, "unknown email")
        expect("GET", "/contact-preferences?entity_id=D9999", None, 404, "unknown id")
        r = expect("GET", "/contact-preferences?entity_id=D-ALEX", None, 200, "Alex's donor id resolves to the person")
        if (r.get("entities") or [{}])[0].get("entity_id") != "P-ALEX":
            fails.append("D-ALEX should resolve to P-ALEX")
        r = expect("GET", f"/contact-preferences?email={dnc_email}", None, 200, "do-not-contact donor")
        e0 = (r.get("entities") or [{}])[0]
        if not e0.get("do_not_contact") or any(x["status"] != "opted_out" for x in e0.get("preferences", [])):
            fails.append("a do-not-contact donor should be opted_out for every purpose")

        # Jump to the end: capped, January items visible, the survey mention carries no ids.
        r = expect("POST", "/clock/advance", {"days": 400}, 200, "advance past the end")
        if r.get("now") != "2027-01-15T23:59:00-06:00" or r.get("capped_at_end") is not True:
            fails.append(f"advancing past the end should cap at 2027-01-15T23:59:00-06:00, got {r.get('now')}")
        evs = expect("GET", "/story/alex", None, 200, "story at the end").get("events", [])
        if not any(e.get("refs", {}).get("gift_ref") == "DEMO-AX-0103" for e in evs):
            fails.append("the third gift should be visible at the end")
        sm = [e for e in evs if e["kind"] == "survey_mention"]
        if len(sm) != 1 or set(sm[0]["refs"]) != {"person_id"}:
            fails.append("the survey mention must carry no response id or other joinable ref")
        if expect("GET", "/story/alex?track=privacy", None, 200, "filter by track").get("count", 0) < 1:
            fails.append("track filter returned nothing for privacy")
    finally:
        call(base, "POST", "/clock/reset", {})
        call(base, "POST", "/outbox/reset", {})
    return fails
