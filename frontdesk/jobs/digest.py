"""Job 3, Reporting: the CEO digest (PRD FR-13, NFR-4; Design 3.4).

Code builds every number, the exceptions and the next actions, in the order of
the pack's examples/weekly-digest-sample.md. People and last week are as of the
last full week (Monday to Sunday); "needs you" is as of now.

Claude may add two or three sentences on top. It sees labelled numbers only, no
names. If the prose holds any number that code did not give it, the prose is
dropped and the plain list stands alone. The check covers the numbers, not the
words around them, so a person still reads the prose beside the list."""

import datetime as dt
import hashlib
import json
import re

from ..claude import ClaudeError
from .onboarding import step_dates
from .reporting import STUCK_LABELS

DIGEST_TASK = """Write two or three plain sentences that open a weekly digest for QWELL's Executive Director.
Say what moved last week and what most needs attention now. Use only the numbers given, written as digits, each with the meaning its label gives it.
Never add, subtract, compare to another week, use percentages or fractions, or write dates. Do not guess at causes."""

ACTIVATION = (("active", "Active"), ("inactive", "Inactive"), ("never_activated", "Never activated"),
              ("paused", "Paused"), ("withdrawn", "Withdrawn"))
NEVER = (("never_no_reply", "No reply from QWELL yet"), ("never_replied_no_offer", "Replied to, no first task offered"),
         ("never_offered_not_done", "Offered a first task, not done yet"))
WEEK = (("new_signups", "New website signups"), ("first_replies", "First replies to website signups"),
        ("agreements_signed", "Volunteer agreements signed"), ("first_tasks_offered", "First tasks offered"),
        ("first_tasks_done", "First tasks completed"), ("drafts_approved", "Front desk messages approved"))
NOW = (("drafts_waiting", "Drafts waiting for approval"), ("people_waiting", "People only a person should answer"),
       ("not_decided", "Signups the front desk has not read yet"), ("stuck", "People stuck in onboarding"))
STUCK_ACTIONS = (("workspace_invite", "CTO", "check why the workspace invite never went out"),
                 ("agreement_sent", "Volunteer manager", "send the volunteer agreement"),
                 ("agreement_signed", "Volunteer manager", "follow up on the unsigned agreement"),
                 ("first_task_offered", "Volunteer manager", "offer a first task"),
                 ("checkin", "Volunteer manager", "check in after the first task"))


def last_full_week(today):
    """(Monday, Sunday) of the last week that has fully passed."""
    day = dt.date.fromisoformat(today[:10])
    end = day - dt.timedelta(days=day.weekday() + 1)
    return (end - dt.timedelta(days=6)).isoformat(), end.isoformat()


def people_dates(state, rows, as_of):
    """Step dates per person up to as_of: the mock's, plus what the front desk
    recorded, plus approved first replies of any outcome. A duplicate signup
    shares the record of the signup that was answered."""
    replies = {}
    for d in state["drafts"].values():
        if d.get("job") == "intake" and d["status"] == "approved" and d.get("approved_at"):
            replies[d["person"]] = d["approved_at"][:10]
    out = {}
    for r in rows:
        ref = r["person_ref"]
        p = state["people"].get(ref, {})
        if p.get("outcome") == "duplicate":
            ref = p.get("duplicate_of", ref)
            p = state["people"].get(ref, {})
        dates = step_dates(p, r)
        if ref in replies:
            dates["welcome_reply"] = min(replies[ref], dates.get("welcome_reply") or replies[ref])
        out[r["person_ref"]] = {k: v for k, v in dates.items() if v <= as_of}
    return out


def build(state, mock, board):
    """Everything in the digest except the prose. No model."""
    today = mock.clock_date()
    start, end = last_full_week(today)
    act = mock.activation(as_of=end)
    counts = act["counts"]
    status = {i["person_ref"]: i for i in act["items"]}
    rows = mock.get("/org/onboarding/status", as_of=end)
    dates = people_dates(state, rows, end)
    signed_up = {r["person_ref"]: status[r["person_ref"]]["signed_up"] for r in rows if r["person_ref"] in status}

    def in_week(day):
        return bool(day) and start <= day[:10] <= end

    never = [r for r, i in status.items() if i["status"] == "never_activated"]
    no_reply = [r for r in never if not dates.get(r, {}).get("welcome_reply")]
    replied = [r for r in never if dates.get(r, {}).get("welcome_reply")]
    waited = [(dt.date.fromisoformat(end) - dt.date.fromisoformat(signed_up.get(r) or status[r]["signed_up"])).days
              for r in no_reply]
    n = {"people": len(status), **{k: counts[k] for k, _ in ACTIVATION},
         "never_no_reply": len(no_reply),
         "never_replied_no_offer": sum(1 for r in replied if not dates[r].get("first_task_offered")),
         "never_offered_not_done": sum(1 for r in replied if dates[r].get("first_task_offered")),
         "no_reply_over_21_days": sum(1 for w in waited if w > 21),
         "oldest_wait_days": max(waited, default=0)}
    signups = mock.get("/org/signups")
    website = {s["signup_id"] for s in signups}   # the pack counts first replies for website signups only
    week = {"new_signups": sum(1 for s in signups if in_week(s["submitted_at"])),
            "first_replies": sum(1 for ref, x in dates.items() if ref in website and in_week(x.get("welcome_reply"))),
            "agreements_signed": sum(1 for x in dates.values() if in_week(x.get("agreement_signed"))),
            "first_tasks_offered": sum(1 for x in dates.values() if in_week(x.get("first_task_offered"))),
            "first_tasks_done": sum(1 for i in status.values() if in_week(i["first_task_on"])),
            "drafts_approved": sum(1 for x in state["drafts"].values()
                                   if x["status"] == "approved" and in_week(x.get("approved_at")))}

    needs = board["needs_you"]
    persons = [i for i in needs if i["kind"] in ("person", "email")]
    by_step = {}
    for p in state["people"].values():
        if p.get("stuck") and p.get("outcome") != "duplicate":
            by_step[p["stuck"]["step"]] = by_step.get(p["stuck"]["step"], 0) + 1
    now = {"drafts_waiting": sum(1 for i in needs if i["kind"] == "draft"), "people_waiting": len(persons),
           "not_decided": board["header"]["waiting_on_reply"], "stuck": board["header"]["stuck"]}
    stuck = [{"step": k, "label": STUCK_LABELS.get(k, k), "count": c}
             for k, c in sorted(by_step.items(), key=lambda x: (-x[1], x[0]))]

    actions = []
    urgent = sum(1 for i in persons if i["urgent"])
    if urgent:
        actions.append({"owner": "Volunteer manager", "what": f"answer the urgent items first ({urgent}), today"})
    if now["not_decided"]:
        actions.append({"owner": "Volunteer manager",
                        "what": f"run the front desk; signups not read yet: {now['not_decided']}"})
    if persons:
        actions.append({"owner": "Volunteer manager",
                        "what": f"answer or hand on the items only a person should handle ({len(persons)})"})
    if now["drafts_waiting"]:
        actions.append({"owner": "Volunteer manager",
                        "what": f"approve, edit or reject the drafts waiting ({now['drafts_waiting']})"})
    for step, owner, what in STUCK_ACTIONS:
        if by_step.get(step):
            actions.append({"owner": owner, "what": f"{what} ({by_step[step]})"})

    def lines(spec, src):
        return [{"key": k, "label": label, "n": src[k]} for k, label in spec]

    return {"date": today, "week_start": start, "as_of": end,
            "numbers": n, "week": week, "now": now, "stuck_by_step": stuck,
            "sections": {"people": lines(ACTIVATION, n), "never": lines(NEVER, n), "week": lines(WEEK, week),
                         "now": lines(NOW, now)},
            "exceptions": [{"person": i["person"], "first_name": i["first_name"], "reason": i["reason"],
                            "urgent": i["urgent"]} for i in persons],
            "actions": actions}


def facts_for(digest):
    """The labelled numbers the model may use. No names, no reasons."""
    f = {"Volunteer pipeline, people in total": digest["numbers"]["people"]}
    for sec, prefix in (("people", "People now: "), ("never", "Of the never activated: "),
                        ("week", "Last week: "), ("now", "Waiting now: ")):
        for x in digest["sections"][sec]:
            f[prefix + x["label"]] = x["n"]
    f["No reply yet and waiting more than 21 days"] = digest["numbers"]["no_reply_over_21_days"]
    for x in digest["stuck_by_step"]:
        f["Stuck now: " + x["label"]] = x["count"]
    return f


UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
NOT_ALLOWED = re.compile(r"%|\b(?:percent|hundreds?|thousands?|millions?|dozens?|half|halves|thirds?|quarters?|"
                         r"twice|double[ds]?|triple[ds]?)\b", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*|\b(?:(?:%s)(?:[- ](?:%s))?|(?:%s))\b" % (
    "|".join(TENS), "|".join(list(UNITS)[1:10]), "|".join(sorted(UNITS, key=len, reverse=True))), re.I)


def numbers_in(text):
    """Every number in the text, as digits or words. "No one" is not a number."""
    out = []
    for tok in NUMBER.findall(re.sub(r"\bno[- ]one\b", "nobody", text, flags=re.I)):
        if tok[0].isdigit():
            t = tok.replace(",", "")
            out.append(int(t) if t.isdigit() else t)
        else:
            out.append(sum(TENS.get(w, UNITS.get(w, 0)) for w in re.split(r"[- ]", tok.lower())))
    return out


def prose_problem(prose, facts):
    """Why the prose can't be shown, or None if every number came from code."""
    if not prose.strip():
        return "it was empty"
    if NOT_ALLOWED.search(prose):
        return "it used a percentage, a fraction or a rounded amount"
    allowed = set(facts.values())
    # "21 days" is the label's own threshold, not a count; nothing else is excused
    wrong = [x for x in numbers_in(re.sub(r"\b21 days\b", "", prose)) if x not in allowed]
    return f"it held a number that is not in the data ({wrong[0]})" if wrong else None


def key_for(digest):
    """Changes when any number does, so old prose never sits above new numbers."""
    return hashlib.sha256(json.dumps([digest["as_of"], facts_for(digest)]).encode()).hexdigest()[:16]


def view(state, mock, board):
    digest = build(state, mock, board)
    saved = state.get("digest") or {}
    fresh = saved.get("key") == key_for(digest)
    digest["prose"] = saved.get("prose") if fresh else None
    digest["prose_note"] = saved.get("note") if fresh else None
    return digest


def write_prose(state, mock, board, claude, store, paused=False):
    """One call. Keeps the prose only if its numbers check out."""
    digest = build(state, mock, board)
    facts = facts_for(digest)
    prose, note = None, None
    if paused:
        note = "The agent is paused, so it wrote no summary. The numbers below come from code."
    else:
        try:
            out = claude.ask("reporting", "digest_prose", {"task": DIGEST_TASK, **facts}, subject_id="digest",
                             max_tokens=400)
            prose = str(out.get("prose") or "").strip()
            problem = prose_problem(prose, facts)
            if problem:
                prose, note = None, f"The agent's summary was dropped because {problem}. The numbers below come from code."
        except ClaudeError:
            note = "The agent could not write a summary. The numbers below come from code."
    store.update(lambda st: st.update(digest={"key": key_for(digest), "as_of": digest["as_of"],
                                              "prose": prose, "note": note}))
    return {**digest, "prose": prose, "prose_note": note}
