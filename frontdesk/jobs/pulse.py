"""Job 3, Reporting: the Pulse tab (PRD FR-17 to FR-20; Design 3.4).

What the agent did and what it cost, by job, plus the brief's January measures.
Every number is counted in code from the store and the mock API. No model here."""

import datetime as dt
import statistics

from .digest import people_dates

JOBS = (("intake", "Intake"), ("onboarding", "Onboarding"), ("gifts", "Gifts"), ("reporting", "Reporting"))
COUNTS = ("made", "waiting", "approved", "edited", "unedited", "rejected", "withdrawn")
RUNS = ("calls", "input_tokens", "output_tokens", "cost_usd")
# Which job each line of settings.example_monthly_volume belongs to, and what one unit is called.
VOLUME = (("signups", "intake", "signups"), ("gifts", "gifts", "gift thank-yous"),
          ("emails_read", "onboarding", "emails read"), ("digests", "reporting", "digests"))


def _day(s):
    return dt.date.fromisoformat(str(s)[:10])


def all_drafts(state):
    """Every draft in one shape. Gift thank-yous live on the gift, not in drafts."""
    out = []
    for x in state["drafts"].values():
        out.append({"job": x["job"], "status": x["status"], "edited": bool(x.get("edited")),
                    "made": x.get("created_at"), "approved": x.get("approved_at"),
                    "closed": x.get("rejected_at")})
    for g in state["gifts"].values():
        ty = g.get("thank_you")
        if ty:
            out.append({"job": "gifts", "status": "pending" if ty["status"] == "draft" else ty["status"],
                        "edited": bool(ty.get("edited")), "made": ty.get("created_at"),
                        "approved": ty.get("approved_at"), "closed": None})
    return out


def edit_rate(row):
    """FR-19: the share of approved drafts a person did not have to change."""
    row["unedited_share"] = round(row["unedited"] / row["approved"], 3) if row["approved"] else None
    return row


def work(state, start=None, end=None):
    """Drafts and Claude calls by job, for all time or for start..end (dates, inclusive).
    In a period, each draft counts on the day the thing happened: made, approved, rejected.
    Waiting is always as of now. Withdrawn drafts carry no date, so only all time shows them."""
    def within(stamp):
        return start is None or (bool(stamp) and start <= str(stamp)[:10] <= end)

    rows = {k: {"job": k, "name": name, **{c: 0 for c in COUNTS}, **{c: 0 for c in RUNS}} for k, name in JOBS}
    for x in all_drafts(state):
        r = rows[x["job"]]
        r["made"] += within(x["made"])
        r["waiting"] += x["status"] in ("pending", "blocked")
        if x["status"] == "approved" and within(x["approved"]):
            r["approved"] += 1
            r["edited" if x["edited"] else "unedited"] += 1
        r["rejected"] += x["status"] == "rejected" and within(x["closed"])
        r["withdrawn"] += x["status"] == "withdrawn" and start is None
    for run in state["runs"]:
        if within(run.get("at")):
            r = rows[run["job"]]
            r["calls"] += 1
            for k in RUNS[1:]:
                r[k] += run[k]
    total = {"job": "total", "name": "Total", **{c: sum(r[c] for r in rows.values()) for c in COUNTS + RUNS}}
    for r in (*rows.values(), total):
        r["cost_usd"] = round(r["cost_usd"], 6)
        edit_rate(r)
    return {"rows": list(rows.values()), "total": total}


def promises(state, today, start, end):
    ps = list((state.get("promises") or {}).values())
    late = [p for p in ps if not p.get("kept") and p.get("due") and today > p["due"]]
    return {"made": len(ps), "kept": sum(1 for p in ps if p.get("kept")), "overdue": len(late),
            "open": sum(1 for p in ps if not p.get("kept")) - len(late),
            "kept_this_week": sum(1 for p in ps if p.get("kept") and start <= p["kept"][:10] <= end)}


def monthly_estimate(all_time, volume):
    """FR-17: the measured average cost of a call in each job, times the example
    volume, at one call per item. A job with no calls yet has nothing to go on."""
    by_job = {r["job"]: r for r in all_time["rows"]}
    lines = []
    for key, job, unit in VOLUME:
        n, r = (volume or {}).get(key), by_job[job]
        if n:
            per = r["cost_usd"] / r["calls"] if r["calls"] else None
            lines.append({"unit": unit, "n": n, "per_call_usd": None if per is None else round(per, 6),
                          "cost_usd": None if per is None else round(per * n, 4)})
    known = [x["cost_usd"] for x in lines if x["cost_usd"] is not None]
    return {"lines": lines, "cost_usd": round(sum(known), 4) if known else None,
            "complete": len(known) == len(lines)}


def share(n, of):
    return {"n": n, "of": of, "share": round(n / of, 3) if of else None}


def january(state, mock, as_of):
    """The brief's January measures, with the definitions in the pack's baseline.json,
    as of the end of as_of. Offers the front desk recorded count along with the pack's."""
    items = mock.activation(as_of=as_of)["items"]
    rows = mock.get("/org/onboarding/status", as_of=as_of)
    dates = people_dates(state, rows, as_of)
    signups = [s for s in mock.get("/org/signups") if s["submitted_at"][:10] <= as_of]
    week_ago = (_day(as_of) - dt.timedelta(days=7)).isoformat()

    eligible = [i for i in items if i["status"] != "withdrawn" and i["signed_up"] <= week_ago]
    started = [i for i in items if i["first_task_on"]]
    # The API gives first and last dates and a 90-day count, not a lifetime count. Only two
    # contributions on one day, more than 90 days ago, would be missed.
    repeat = [i for i in started if i["contributions_90d"] >= 2 or i["last_contribution_on"] != i["first_task_on"]]

    def unassigned(s):
        # A status set after as_of had not happened yet; until then the signup was new or contacted.
        waiting = s["status"] in ("new", "contacted") or str(s["status_updated"])[:10] > as_of
        return waiting and not dates.get(s["signup_id"], {}).get("first_task_offered")

    touches = [r["lead_touches"] for r in rows if r["lead_touches"] is not None]
    waits = [(_day(s["first_reply_on"]) - _day(s["submitted_at"])).days for s in signups
             if s["first_reply_on"] and s["first_reply_on"][:10] <= as_of]
    return {"as_of": as_of,
            "first_task_7_days": share(sum(1 for i in eligible if i["days_to_first_task"] is not None
                                           and i["days_to_first_task"] <= 7), len(eligible)),
            "repeat": share(len(repeat), len(started)),
            "unassigned": {"n": sum(1 for s in signups if unassigned(s)), "of": len(signups)},
            "lead_touches": {"n": sum(touches), "people": len(touches),
                             "per_person": round(sum(touches) / len(touches), 2)} if touches else None,
            "first_reply_median_days": statistics.median(waits) if waits else None}


def first_replies(state, signups):
    """FR-18: signups with a first reply approved here, as of now. A linked duplicate
    is answered by the one reply. no_reply_due: already placed, paused or withdrawn
    when the front desk read them, so it drafts nothing."""
    approved = {x["person"]: x["approved_at"] for x in state["drafts"].values()
                if x["job"] == "intake" and x["status"] == "approved" and x.get("approved_at")}
    n = fast = none_due = 0
    for s in signups:
        p = state["people"].get(s["signup_id"], {})
        ref = p.get("duplicate_of") if p.get("outcome") == "duplicate" else s["signup_id"]
        if state["people"].get(ref, {}).get("outcome") in ("on_roster", "on_hold"):
            none_due += 1
        if ref in approved:
            n += 1
            fast += (_day(approved[ref]) - _day(s["submitted_at"])).days <= 2
    return {**share(n, len(signups)), "within_2_days": fast, "no_reply_due": none_due}


def view(state, mock, settings):
    today = mock.clock_date()
    start = (_day(today) - dt.timedelta(days=6)).isoformat()
    yesterday = (_day(today) - dt.timedelta(days=1)).isoformat()   # the last day that has fully passed
    all_time = work(state)
    return {"date": today, "week_start": start, "all": all_time, "week": work(state, start, today),
            "promises": promises(state, today, start, today),
            "monthly": monthly_estimate(all_time, settings.get("example_monthly_volume")),
            "january": january(state, mock, yesterday),
            "first_replies": first_replies(state, mock.get("/org/signups"))}
