"""Job 3, Reporting: the Board columns and the Needs you list, computed in
code from the store and the mock API (PRD FR-10, AC-21). No model here.
Stuck and step come from the Onboarding job (jobs/onboarding.py)."""

from ..rules import CRISIS_RESOURCES

COLUMNS = ("to_reply", "waiting_on_them", "needs_you", "stuck", "done")
COLUMN_NAMES = {"to_reply": "To reply", "waiting_on_them": "Waiting on them", "needs_you": "Needs you",
                "stuck": "Stuck", "done": "Done"}
OUTCOME_NAMES = {"move_forward": "Move forward", "not_a_fit_right_now": "Not a fit right now",
                 "needs_a_person": "Needs a person", "duplicate": "Duplicate", "on_hold": "On hold",
                 "on_roster": "On the roster"}
STUCK_LABELS = {"agreement_sent": "agreement never sent", "agreement_signed": "agreement not signed",
                "workspace_invite": "workspace invite never sent", "first_task_offered": "no first task offered",
                "checkin": "no check-in after the first task"}


def column_for(sid, people, drafts, signups_by_id, waiting_drafts=frozenset()):
    """waiting_drafts: people with an onboarding draft waiting for approval."""
    p = people.get(sid)
    if p is None:
        return "to_reply"
    if p.get("outcome") == "duplicate" and p.get("duplicate_of") in people:
        return column_for(p["duplicate_of"], people, drafts, signups_by_id, waiting_drafts)
    if p.get("stuck"):
        return "stuck"
    if sid in waiting_drafts:
        return "needs_you"
    if p.get("handled"):
        return "waiting_on_them"
    if p.get("outcome") == "needs_a_person":
        return "needs_you"
    d = drafts.get(p.get("draft") or "")
    if d:
        if d["status"] in ("pending", "blocked", "rejected"):
            return "needs_you"
        return "done" if p.get("done") else "waiting_on_them"
    if p.get("outcome") == "on_hold":
        s = signups_by_id.get(sid, {})
        return "done" if s.get("status") == "withdrawn" else "waiting_on_them"
    return "done" if p.get("done") else "waiting_on_them"


def needs_you_items(state, signups_by_id, opps_by_id):
    people, drafts = state["people"], state["drafts"]
    items = []
    for sid, p in people.items():
        if p.get("handled") or p.get("outcome") == "duplicate":
            continue
        s = signups_by_id.get(sid, {})
        words = {"skills": s.get("skills_free_text"), "availability": s.get("availability_free_text"),
                 "interests": s.get("interests_free_text")}
        base = {"person": sid, "first_name": p.get("first_name"), "outcome": p.get("outcome"),
                "outcome_name": OUTCOME_NAMES.get(p.get("outcome"), p.get("outcome")),
                "reason": p.get("reason"), "reason_quote": p.get("reason_quote"), "words": words,
                "signup_ids": p.get("signup_ids", [sid]), "urgent": bool(p.get("urgent")),
                "resources": p.get("resources"), "check_failed": p.get("check_failed"),
                "possible_match": [opps_by_id.get(o, {"opp_id": o}) for o in p.get("possible_match") or []],
                "job": "Intake"}
        d = drafts.get(p.get("draft") or "")
        if d and d["status"] in ("pending", "blocked", "rejected"):
            items.append({**base, "kind": "draft", "draft": d,
                          "opp": opps_by_id.get(d.get("opp_id") or "") if d.get("opp_id") else None})
        elif not d and p.get("outcome") == "needs_a_person":
            items.append({**base, "kind": "person"})
    by_hand = []   # stuck people QWELL onboarded itself: one summary card (OQ-BD1)
    for sid, p in people.items():   # Onboarding: stuck people and emails that need a person (Tasks 7, 8)
        if p.get("outcome") == "duplicate":
            continue
        st = p.get("stuck")
        if st and p.get("stuck_ack") != st["key"]:
            item = {"person": sid, "first_name": p.get("first_name"), "kind": "stuck", "job": "Onboarding",
                    "outcome": p.get("outcome"), "outcome_name": f"Stuck: {p.get('step') or st['step']}",
                    "reason": st["note"], "urgent": False, "words": {}, "stuck_key": st["key"],
                    "stuck_step": st["step"]}
            ours = p.get("onboarding_by_front_desk") or p.get("outcome") == "on_roster"
            (items if ours else by_hand).append(item)
    if by_hand:
        n = {}
        for i in by_hand:
            n[i["stuck_step"]] = n.get(i["stuck_step"], 0) + 1
        by_hand.sort(key=lambda i: (n[i["stuck_step"]], i["stuck_step"], i["person"]))   # rarest problem first
        items.append({"person": "", "first_name": None, "kind": "stuck_summary", "job": "Onboarding", "outcome": None,
                      "outcome_name": "Stuck, onboarded by hand", "urgent": False, "words": {}, "reason": None,
                      "count": len(by_hand), "people": by_hand,
                      "by_step": [{"step": k, "label": STUCK_LABELS.get(k, k), "count": c}
                                  for k, c in sorted(n.items(), key=lambda x: (-x[1], x[0]))]})
    for mid, rec in (state.get("inbox") or {}).items():
        np = rec.get("needs_person")
        if np and not rec.get("handled") and rec["person"] in people:
            p = people[rec["person"]]
            items.append({"person": rec["person"], "first_name": p.get("first_name"), "kind": "email",
                          "job": "Onboarding", "outcome": p.get("outcome"), "outcome_name": "Email needs a person",
                          "reason": f"{np['reason']} (message {mid}, received {rec['received_at'][:10]})",
                          "urgent": bool(np.get("urgent")), "words": {}, "message_id": mid,
                          "resources": CRISIS_RESOURCES if np.get("urgent") else None})
    for d in drafts.values():   # onboarding drafts (Task 7) wait here too
        if d.get("job") != "intake" and d["status"] in ("pending", "blocked") and d.get("person") in people:
            p = people[d["person"]]
            items.append({"person": d["person"], "first_name": p.get("first_name"), "kind": "draft", "draft": d,
                          "outcome": p.get("outcome"), "outcome_name": d.get("kind", "").replace("_", " "),
                          "reason": d.get("why"), "urgent": False, "words": {}, "job": "Onboarding",
                          "opp": opps_by_id.get(d.get("opp_id") or "") if d.get("opp_id") else None})
    order = {"person": 0, "email": 1, "draft": 2, "stuck": 3, "stuck_summary": 4}
    items.sort(key=lambda i: (not i["urgent"], order.get(i["kind"], 5), i["person"]))
    return items


def board(state, signups, opps):
    by_id = {s["signup_id"]: s for s in signups}
    opps_by_id = {o["opp_id"]: o for o in opps}
    cols = {c: [] for c in COLUMNS}
    waiting = {d["person"] for d in state["drafts"].values()
               if d.get("job") == "onboarding" and d["status"] in ("pending", "blocked")}
    for s in sorted(signups, key=lambda s: s["submitted_at"]):
        sid = s["signup_id"]
        p = state["people"].get(sid, {})
        col = column_for(sid, state["people"], state["drafts"], by_id, waiting)
        cols[col].append({"person": sid, "first_name": s["first_name"], "outcome": p.get("outcome"),
                          "outcome_name": OUTCOME_NAMES.get(p.get("outcome"), "Not decided yet"),
                          "note": ((p.get("stuck") or {}).get("note") if col == "stuck" else p.get("reason"))
                          if col != "to_reply" else "No decision yet. Press Run.",
                          "step": p.get("step"), "days_stuck": p.get("days_stuck")})
    needs = needs_you_items(state, by_id, opps_by_id)
    return {"columns": cols, "column_names": COLUMN_NAMES, "needs_you": needs,
            "header": {"waiting_on_reply": len(cols["to_reply"]), "needs_you": len(needs),
                       "stuck": len(cols["stuck"])}}
