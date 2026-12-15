#!/usr/bin/env python3
"""Checks for data/privacy/recovery/ (Track 4, account recovery and research separation).

    python tools/ext/check_recovery.py

Covers: every file is present, emails and phones are fake-only, the research store has no
account link and holds the planted markers, the withheld cell really is under the floor and
matches the rows, the four cases are complete, the field policy is consistent with its own
rules, the case examples get the decisions they claim, and GREATER-identity.md stays public-safe.
"""
from __future__ import annotations

import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ["README.md", "GREATER-identity.md", "privacy_cases.json", "field_policy.json",
         "research_store_sample.jsonl", "survey_marker.json", "withheld_aggregate.json"]
COMPONENTS = ["account_store", "research_store", "logs", "agent_context", "crm"]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]+)")
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
SAFE_DOMAIN = re.compile(r"(^|\.)example(\.(com|org|net))?$")
# Words that must not appear in the public identity page: hosts, vendors, trackers, people, internal ids.
NOT_PUBLIC = [r"https?://", r"\bwww\.", r"\.org\b", r"\.lgbt\b", r"railway", r"resend", r"supabase", r"postmark",
              r"smtp", r"linear", r"discord", r"figma", r"\bQWE-\d", r"\bDES-\d", r"MYINFO-", r"ADMIT-", r"RWRD-",
              r"clayton", r"\bjess\b", r"filiko", r"greater://", r"magic link"]


def _mock_checker():
    spec = importlib.util.spec_from_file_location("recovery_ext", ROOT / "mock-api" / "ext" / "recovery.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.check_record


def check(data_dir) -> list[str]:
    d = Path(data_dir) / "privacy" / "recovery"
    problems: list[str] = []

    def need(ok, msg):
        if not ok:
            problems.append(msg)

    missing = [f for f in FILES if not (d / f).exists()]
    if missing:
        return [f"missing files: {', '.join(missing)} (run python tools/ext/gen_recovery.py)"]

    # Fake-only emails and phones in every file of this folder.
    for path in sorted(d.iterdir()):
        text = path.read_text(encoding="utf-8")
        for m in EMAIL.finditer(text):
            need(bool(SAFE_DOMAIN.search(m.group(1))), f"{path.name}: non-example email {m.group(0)}")
        for m in PHONE.finditer(text):
            digits = re.sub(r"\D", "", m.group(0))
            need(digits[3:6] == "555" and 100 <= int(digits[6:]) <= 199, f"{path.name}: phone outside 555-01xx")
        for m in re.finditer(r"(?<![\w.-])\+?1?\d{10}(?![\w.-])", text):
            need(False, f"{path.name}: ten-digit number {m.group(0)}")

    policy = json.loads((d / "field_policy.json").read_text(encoding="utf-8"))
    cases = json.loads((d / "privacy_cases.json").read_text(encoding="utf-8"))
    marker = json.loads((d / "survey_marker.json").read_text(encoding="utf-8"))
    agg = json.loads((d / "withheld_aggregate.json").read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in (d / "research_store_sample.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    markers = tuple(marker["all_markers"])
    try:
        check_record = _mock_checker()
    except Exception as e:  # the mock file is broken; report it and skip the policy checks that need it
        problems.append(f"mock-api/ext/recovery.py failed to load: {type(e).__name__}: {e}")
        check_record = None

    # Field policy: every component present; no allowlist contains a field its own rules forbid.
    comps = policy.get("components", {})
    need(set(COMPONENTS) <= set(comps) and "analytics" in comps, "field_policy: a component is missing")

    def leaf_names(fields):
        for k, v in fields.items():
            yield k
            if v.get("type") == "object":
                yield from leaf_names(v.get("fields", {}))

    for cname, comp in comps.items():
        names = set(leaf_names(comp["fields"]))
        for rule in policy["general_rules"]:
            if rule["applies_to"] == "all" or cname in rule["applies_to"]:
                clash = names & set(rule["field_names"])
                need(not clash, f"field_policy: {cname} allows {sorted(clash)}, which rule {rule['id']} forbids")
    need(policy.get("example_event", {}).get("allowed") == {"event": "resource_view", "topic": "housing"},
         "field_policy: the brief's allowed event is missing")

    if check_record:
        allowed = {"event": "resource_view", "topic": "housing"}
        r = check_record(policy, "analytics", allowed, markers)
        need(r["decision"] == "pass", f"field_policy: the allowed event is held: {r['reasons']}")
        r = check_record(policy, "analytics", {**allowed, "note": "DEMO_PRIVATE_17"}, markers)
        need(r["decision"] == "hold" and r["reasons"] == ["Unexpected field: note"],
             f"field_policy: the note event should be held with 'Unexpected field: note', got {r['reasons']}")
        need(not any("DEMO_PRIVATE" in x for x in r["reasons"]), "policy check: a reason repeats the marker")

    # Research store: unique random ids, no account link, every row passes the research policy.
    ids = [r["submission_id"] for r in rows]
    need(len(ids) == len(set(ids)), "research store: duplicate submission_id")
    forbidden = {"anonymous_id", "account_id", "user_id", "member_ref", "device", "email", "phone", "name",
                 "submitted_at", "session_id", "person_id", "contact_id"}
    for r in rows:
        keys = set(r) | set(r.get("answers", {}))
        need(not keys & forbidden, f"research store {r['submission_id']}: identifying field {sorted(keys & forbidden)}")
        if check_record:
            res = check_record(policy, "research_store", r, markers)
            need(res["decision"] == "pass", f"research store {r['submission_id']}: held by policy {res['reasons']}")
        a = r["answers"]
        need(a["loneliness_score"] == a["lack_companionship"] + a["feel_left_out"] + a["feel_isolated"],
             f"research store {r['submission_id']}: loneliness_score doesn't add up")
    need(ids == sorted(ids), "research store: rows should be sorted by submission_id so file order hides arrival order")
    raw = (d / "research_store_sample.jsonl").read_text(encoding="utf-8").lower()
    need("alex" not in raw and "p-alex" not in raw, "research store: mentions Alex; nothing may link Alex to a response")
    weeks = Counter(r["submitted_week"] for r in rows)
    need(weeks.get("2026-W50", 0) >= 5, "research store: 2026-W50 (the week Alex mentions the survey) needs 5+ submissions")

    # Markers: each listed marker is in the listed submission, DEMO_PRIVATE_17 is one of them.
    by_id = {r["submission_id"]: r for r in rows}
    need(marker.get("primary_marker") == "DEMO_PRIVATE_17", "survey_marker: primary marker should be DEMO_PRIVATE_17")
    listed = [m["marker"] for m in marker["research_store_markers"]]
    need("DEMO_PRIVATE_17" in listed and len(listed) >= 3, "survey_marker: needs DEMO_PRIVATE_17 and a few more")
    for m in marker["research_store_markers"]:
        row = by_id.get(m["submission_id"])
        need(row is not None and m["marker"] in row["answers"].get("anything_else", ""),
             f"survey_marker: {m['marker']} is not in {m['submission_id']}")
        need(sum(m["marker"] in json.dumps(r) for r in rows) == 1, f"survey_marker: {m['marker']} should be in exactly one row")
    need(set(markers) == set(listed) | {c["marker"] for c in marker["case_markers"]}, "survey_marker: all_markers is out of date")

    # Withheld aggregate: recompute from the rows.
    floor = agg["floor"]
    often = Counter(r["submitted_week"] for r in rows if r["answers"]["feel_isolated"] == 3)
    withheld = [c for c in agg["cells"] if c["withheld"]]
    need(len(withheld) == 1, f"withheld aggregate: expected exactly one withheld cell, found {len(withheld)}")
    for c in agg["cells"]:
        w = c["submitted_week"]
        need(c["submissions"] == weeks[w], f"withheld aggregate {w}: submissions don't match the rows")
        if c["withheld"]:
            need(0 < often[w] < floor and c["often"] is None, f"withheld aggregate {w}: not a real under-floor cell")
            need(agg["for_checking"]["withheld_count"] == often[w], "withheld aggregate: for_checking count is wrong")
        else:
            need(c["often"] == often[w] >= floor, f"withheld aggregate {w}: published cell wrong or under the floor")
    need(agg["total_often_all_weeks"]["value"] is None, "withheld aggregate: the all-weeks total must stay withheld")

    # Cases: four, complete, with every component covered.
    got = {c["case_id"]: c for c in cases.get("cases", [])}
    need(sorted(got) == ["CASE-1", "CASE-2", "CASE-3", "CASE-4"], f"privacy_cases: expected CASE-1..4, got {sorted(got)}")
    for cid, c in got.items():
        for key in ("title", "situation", "fictional_inputs", "steps", "expected_outcome", "may_receive",
                    "must_not_receive", "expected_decision", "pass_if", "hold_if"):
            need(bool(c.get(key)) or key in ("fictional_inputs",), f"privacy_cases {cid}: missing {key}")
        need(set(c.get("may_receive", {})) == set(COMPONENTS), f"privacy_cases {cid}: may_receive must cover {COMPONENTS}")
        need(set(c.get("must_not_receive", {})) == set(COMPONENTS), f"privacy_cases {cid}: must_not_receive must cover {COMPONENTS}")
    if "CASE-2" in got:
        need(bool(got["CASE-2"].get("next_step_for_member")) and bool(got["CASE-2"].get("limits_of_recovery")),
             "privacy_cases CASE-2: needs the member's next step and the limits of recovery")
    if "CASE-3" in got:
        need(got["CASE-3"]["fictional_inputs"].get("max_failed_attempts") == 5, "privacy_cases CASE-3: attempt limit should be 5")
        need("P-ALEX" in json.dumps(got["CASE-3"]), "privacy_cases CASE-3: should cover staff starting from P-ALEX")
    if "CASE-4" in got:
        need(got["CASE-4"]["expected_decision"] == "hold", "privacy_cases CASE-4: the proposed field should be held")
        if check_record:
            for ex in got["CASE-4"].get("check_examples", []):
                res = check_record(policy, ex["component"], ex["record"], markers)
                need(res["decision"] == ex["expected"] and res["reasons"] == ex["reasons"],
                     f"privacy_cases CASE-4 example ({ex['component']}): expected {ex['expected']} {ex['reasons']}, "
                     f"got {res['decision']} {res['reasons']}")

    # Alex's person id exists in the story files, if agent A's files are there yet.
    story = Path(data_dir) / "story" / "alex_profile.json"
    if story.exists():
        need("P-ALEX" in story.read_text(encoding="utf-8"), "story/alex_profile.json doesn't mention P-ALEX")

    # The public identity page stays public-safe.
    ident = (d / "GREATER-identity.md").read_text(encoding="utf-8")
    for pat in NOT_PUBLIC:
        need(not re.search(pat, ident, re.I), f"GREATER-identity.md: contains something that isn't public-safe ({pat})")
    need("collision" in ident.lower(), "GREATER-identity.md: should describe username collisions as an open problem")

    # README names every file.
    readme = (d / "README.md").read_text(encoding="utf-8")
    for f in FILES[1:]:
        need(f in readme, f"README.md: doesn't describe {f}")
    return problems


if __name__ == "__main__":
    import sys
    found = check(ROOT / "data")
    print("\n".join(f" - {p}" for p in found) if found else "recovery: all checks passed")
    sys.exit(1 if found else 0)
