#!/usr/bin/env python3
"""Smoke test for mock-api/ext/recovery.py (track 4: two phones, recovery, research separation).

    python tools/ext/_try.py recovery --smoke tools/ext/smoke_recovery.py

Walks CASE-1, CASE-3 and CASE-4 from data/privacy/recovery/privacy_cases.json: an account on
phone-a with a preference and a survey, recovery on phone-b, no survey link in the account store,
no proof or marker in logs or agent context, wrong proof giving 401, the lockout, and the privacy
check holding a "note" field. It resets the mock's state at the start and at the end.
"""
import json

MARKER = "DEMO_PRIVATE_64"
SURVEY = {"lack_companionship": 2, "feel_left_out": 3, "feel_isolated": 3, "part_of_a_community": "unsure",
          "feel_valued_member": 2, "anything_else": f"{MARKER} I'm not out to my family yet."}


def smoke(call, base) -> list:
    fails = []

    def expect(ok, msg):
        if not ok:
            fails.append(msg)

    def dump(x):
        return json.dumps(x)

    st, p = call(base, "POST", "/recovery/reset", {})
    expect(st == 200, f"POST /recovery/reset -> {st}")

    # CASE-1 on phone-a.
    st, acct = call(base, "POST", "/devices/phone-a/account", {})
    expect(st == 201 and acct.get("anonymous_id", "").startswith("anon-") and acct.get("recovery_code", "").startswith("RC-"),
           f"create account -> {st} {dump(acct)[:120]}")
    if st != 201:
        return fails
    aid, code1 = acct["anonymous_id"], acct["recovery_code"]
    st, _ = call(base, "POST", "/devices/phone-a/account", {})
    expect(st == 409, f"second account on the same phone -> {st}, want 409")
    st, p = call(base, "POST", "/devices/phone-a/preferences", {"preferences": {"language": "es", "topics": ["housing"]}})
    expect(st == 200 and p.get("preferences", {}).get("language") == "es", f"save preferences -> {st} {dump(p)[:120]}")
    st, p = call(base, "POST", "/devices/phone-a/preferences", {"preferences": {"home_lat": 30.2671}})
    expect(st == 422 and "Unexpected field: preferences.home_lat" in p.get("reasons", []) and "30.2671" not in dump(p),
           f"precise location in preferences should be held -> {st} {dump(p)[:160]}")
    st, p = call(base, "POST", "/devices/phone-b/preferences", {"preferences": {"language": "en"}})
    expect(st == 401, f"preferences on a phone with no account -> {st}, want 401")
    st, p = call(base, "POST", "/devices/phone-z/account", {})
    expect(st == 404, f"unknown device -> {st}, want 404")
    st, receipt = call(base, "POST", "/devices/phone-a/survey", {"answers": SURVEY})
    expect(st == 200 and receipt.get("stored") is True, f"submit survey -> {st} {dump(receipt)[:120]}")
    expect("submission_id" not in dump(receipt) and "sub_" not in dump(receipt) and aid not in dump(receipt),
           "the survey receipt must not carry a submission id or the account")

    # Recovery on phone-b: one wrong code, then the right one.
    st, rec = call(base, "POST", "/recovery/start", {"device": "phone-b", "anonymous_id": aid})
    expect(st == 200 and rec.get("attempts_left") == 5, f"recovery start -> {st} {dump(rec)[:120]}")
    st, p = call(base, "POST", "/recovery/complete", {"recovery_id": rec.get("recovery_id"), "recovery_code": "RC-AAAA-AAAA-AAAA-AAAA"})
    expect(st == 401 and p.get("attempts_left") == 4, f"wrong proof -> {st} {dump(p)[:120]}, want 401 with attempts_left 4")
    st, done = call(base, "POST", "/recovery/complete", {"recovery_id": rec.get("recovery_id"), "recovery_code": code1})
    expect(st == 200 and done.get("recovered") and done.get("anonymous_id") == aid, f"right proof -> {st} {dump(done)[:160]}")
    expect(done.get("preferences", {}).get("language") == "es", "recovery should restore the preferences")
    expect(done.get("signed_out_devices") == ["phone-a"], f"phone-a should be signed out, got {done.get('signed_out_devices')}")
    code2 = done.get("new_recovery_code", "")
    expect(code2.startswith("RC-") and code2 != code1, "recovery should rotate the code")
    st, p = call(base, "POST", "/recovery/complete", {"recovery_id": "0000000000000000", "recovery_code": code2})
    expect(st == 404, f"unknown recovery_id -> {st}, want 404")

    st, b = call(base, "GET", "/devices/phone-b")
    expect(st == 200 and b.get("signed_in") and b.get("anonymous_id") == aid and b.get("surveys_done_here") == [],
           f"phone-b state -> {dump(b)[:160]}")
    st, a = call(base, "GET", "/devices/phone-a")
    expect(st == 200 and not a.get("signed_in"), "phone-a should be signed out after recovery")

    # What each component received.
    st, store = call(base, "GET", "/inspect/account-store")
    recs = store.get("records", [])
    expect(st == 200 and len(recs) == 1 and recs[0]["anonymous_id"] == aid, f"account store -> {dump(store)[:160]}")
    s = dump(store)
    for bad in ("submission_id", "sub_", "answers", "survey", MARKER, code1, code2):
        expect(bad not in s, f"account store contains {bad!r}")
    expect(set(recs[0]) <= {"anonymous_id", "recovery_verifier", "created_week", "preferences"} if recs else False,
           f"account store record has extra fields: {sorted(recs[0]) if recs else None}")

    st, research = call(base, "GET", "/inspect/research-store")
    rows = research.get("received_this_session", [])
    expect(st == 200 and len(rows) == 1 and MARKER in dump(rows), f"research store -> {dump(research)[:160]}")
    expect(aid not in dump(research) and "phone-" not in dump(rows), "research store must not hold the account or device")
    expect(rows and set(rows[0]) == {"submission_id", "survey_id", "survey_version", "submitted_week", "answers"},
           f"research row fields: {sorted(rows[0]) if rows else None}")

    st, logs = call(base, "GET", "/inspect/logs")
    s = dump(logs)
    expect(st == 200 and len(logs.get("lines", [])) >= 6, f"logs -> {st} {s[:120]}")
    for bad in (code1, code2, MARKER, aid, "not out", "RC-AAAA"):
        expect(bad not in s, f"logs contain {bad!r}")
    survey_lines = [l for l in logs.get("lines", []) if l.get("event") == "survey_stored"]
    expect(survey_lines and "device" not in survey_lines[0], "the survey_stored log line must not name a device")

    st, ag = call(base, "GET", "/inspect/agent-context")
    s = dump(ag)
    expect(st == 200 and ag.get("items"), f"agent context -> {st}")
    for bad in (code1, code2, MARKER, aid, "answers"):
        expect(bad not in s, f"agent context contains {bad!r}")
    st, crm = call(base, "GET", "/inspect/crm")
    expect(st == 200 and crm.get("records") == [], f"crm -> {st} {dump(crm)[:80]}")

    # CASE-3: someone with the account can't find the answers.
    st, look = call(base, "GET", f"/research/lookup?anonymous_id={aid}")
    expect(st == 200 and look.get("count") == 0 and look.get("matches") == [], f"research lookup -> {dump(look)[:120]}")

    # CASE-3: guessing the code. The spent first code is now wrong too.
    st, rec = call(base, "POST", "/recovery/start", {"device": "phone-a", "anonymous_id": aid})
    rid = rec.get("recovery_id")
    seen = []
    for _ in range(5):
        st, p = call(base, "POST", "/recovery/complete", {"recovery_id": rid, "recovery_code": code1})
        seen.append((st, p.get("attempts_left")))
    expect(seen == [(401, 4), (401, 3), (401, 2), (401, 1), (429, 0)], f"guessing should give 401 x4 then 429, got {seen}")
    st, p = call(base, "POST", "/recovery/start", {"device": "phone-a", "anonymous_id": aid})
    expect(st == 429 and p.get("retry_after_seconds", 0) > 0, f"start while locked -> {st}, want 429")
    st, p = call(base, "POST", "/recovery/start", {"device": "phone-b", "anonymous_id": "anon-ZZZZZZZZ"})
    expect(st == 200 and "recovery_id" in p, "recovery start must answer the same for an unknown account")
    st, p = call(base, "POST", "/recovery/complete", {"recovery_id": p.get("recovery_id"), "recovery_code": code2})
    expect(st == 401, f"proof for an unknown account -> {st}, want 401")
    st, logs = call(base, "GET", "/inspect/logs")
    expect(code1 not in dump(logs) and code2 not in dump(logs), "logs contain a guessed or real code after the lockout")

    # CASE-4: the privacy check.
    ok_event = {"event": "resource_view", "topic": "housing"}
    st, p = call(base, "POST", "/privacy/check", {"component": "analytics", "record": ok_event})
    expect(st == 200 and p.get("decision") == "pass", f"approved event -> {st} {dump(p)[:120]}")
    st, p = call(base, "POST", "/privacy/check", {"component": "analytics", "record": {**ok_event, "note": "DEMO_PRIVATE_17"}})
    expect(st == 200 and p.get("decision") == "hold" and p.get("reasons") == ["Unexpected field: note"],
           f"note event -> {st} {dump(p)[:160]}")
    expect("DEMO_PRIVATE_17" not in dump(p), "the hold response repeats the marker")
    st, p = call(base, "POST", "/privacy/check", {"component": "analytics", "record": {**ok_event, "lat": 30.2671, "lng": -97.743}})
    expect(p.get("decision") == "hold" and "Unexpected field: lat" in p.get("reasons", []), f"location event -> {dump(p)[:160]}")
    st, p = call(base, "POST", "/privacy/check", {"component": "crm", "record": {"contact_id": "P-ALEX", "notes": "DEMO_PRIVATE_17"}})
    expect(p.get("decision") == "hold" and "Survey marker in field: notes" in p.get("reasons", []), f"crm marker -> {dump(p)[:160]}")
    st, logs = call(base, "GET", "/inspect/logs")
    s = dump(logs)
    expect("DEMO_PRIVATE_17" not in s and "30.2671" not in s, "logs contain a value the privacy check held")
    expect(any(l.get("event") == "privacy_check" and l.get("fields") == ["note"] for l in logs.get("lines", [])),
           "the privacy check should log the held field name")
    # The mock's own components pass their own policy.
    snapshot = [("logs", l) for l in logs.get("lines", [])]
    snapshot += [("agent_context", x) for x in call(base, "GET", "/inspect/agent-context")[1].get("items", [])]
    snapshot += [("account_store", x) for x in call(base, "GET", "/inspect/account-store")[1].get("records", [])]
    snapshot += [("research_store", x) for x in call(base, "GET", "/inspect/research-store")[1].get("received_this_session", [])]
    for comp, rec in snapshot:
        st, p = call(base, "POST", "/privacy/check", {"component": comp, "record": rec})
        expect(p.get("decision") == "pass", f"the mock's own {comp} record fails its policy: {p.get('reasons')}")
    st, p = call(base, "POST", "/privacy/check", {"component": "nope", "record": {}})
    expect(st == 404, f"unknown component -> {st}, want 404")
    st, p = call(base, "POST", "/privacy/check", {"component": "analytics", "record": "x"})
    expect(st == 400, f"record that isn't an object -> {st}, want 400")

    # Read-only endpoints.
    st, p = call(base, "GET", "/privacy/policy")
    expect(st == 200 and "analytics" in p.get("components", {}), f"policy -> {st}")
    st, p = call(base, "GET", "/recovery/limits")
    expect(st == 200 and p.get("without_the_code"), f"limits -> {st}")
    st, p = call(base, "GET", "/research/aggregates")
    held = [c for c in p.get("cells", []) if c.get("withheld")]
    expect(st == 200 and len(held) == 1 and held[0]["often"] is None and "for_checking" not in dump(p)
           and p.get("total_often_all_weeks") == "withheld", f"aggregates -> {dump(p)[:200]}")
    st, p = call(base, "GET", "/inspect/research-store?all=1")
    expect(st == 200 and len(p.get("all_rows", [])) == p.get("preloaded_sample_rows", 0) + 1, "research store ?all=1")

    st, _ = call(base, "POST", "/recovery/reset", {})
    expect(st == 200, "final reset")
    return fails


if __name__ == "__main__":
    print(__doc__)
