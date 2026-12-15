"""Live checks on the real model (PRD AC-1 to AC-6, AC-18 thank-you), run once
the key works:

    python -m frontdesk.tests.live_intake

Starts its own mock API on port 8899 and a throwaway store, runs intake at
signup time (AC-2) and on event day (AC-1, AC-3 to AC-6), drafts the gift
thank-you, and prints a pass or fail line per check with tokens and cost.
Nothing is sent. Costs a few cents on Haiku 5.5."""

import json
import sys
import tempfile
from pathlib import Path

from frontdesk import gifts
from frontdesk.claude import Claude
from frontdesk.jobs.intake import Intake
from frontdesk.messages import has_required_lines
from frontdesk.store import Store
from frontdesk.tests.helpers import Harness

NOTICE = "Dec 10, 2026. Juniper Circle gave $250 for volunteer training. Gift reference DEMO-017."


def main():
    results, h = [], Harness(mock_port=8899, app_port=8898)
    try:
        def check(name, ok, detail=""):
            results.append(ok)
            print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")

        tmp = tempfile.TemporaryDirectory()
        store = Store(Path(tmp.name) / "s.json")
        claude = Claude(h.app.settings, store=store, error_log=Path(tmp.name) / "e.log")
        intake = Intake(h.mock, claude, store, h.app.settings)

        intake.run()                                   # signup time
        st = store.load()
        alex = st["people"]["SU-ALEX"]
        d = st["drafts"].get(alex.get("draft") or "", {})
        check("AC-2 Alex moves forward to a matching remote role",
              alex["outcome"] == "move_forward" and alex.get("opp_id") == "OPP-101",
              f"outcome={alex['outcome']} opp={alex.get('opp_id')} minutes={alex.get('minutes_per_week')} "
              f"reason={alex.get('reason')!r}")
        print("      Alex draft:", json.dumps(d.get("body", ""))[:600])

        h.mock.post("/clock/advance", {"to": "event_day"})
        store = Store(Path(tmp.name) / "event_day.json")   # fresh: decide everyone against event-day roles
        claude = Claude(h.app.settings, store=store, error_log=Path(tmp.name) / "e.log")
        intake = Intake(h.mock, claude, store, h.app.settings)
        intake.run()                                   # event day
        st = store.load()
        people, drafts = st["people"], st["drafts"]
        signups = h.mock.get("/org/signups")
        check("AC-1 every signup has one decision", set(people) == {s["signup_id"] for s in signups},
              f"{len(people)} records for {len(signups)} signups")
        nf = [p for p in people.values() if p["outcome"] == "not_a_fit_right_now" and p.get("draft")]
        check("AC-3 at least one not-a-fit reply with a draft", bool(nf), f"{len(nf)} not-a-fit drafts")
        check("AC-4 SU-0044 and SU-0031 need a person, no draft",
              all(people[x]["outcome"] == "needs_a_person" and not people[x]["draft"] for x in ("SU-0044", "SU-0031")))
        p47 = people["SU-0047"]
        body47 = drafts.get(p47.get("draft") or "", {}).get("body", "")
        check("AC-6 SU-0047 draft in Spanish", p47.get("language") == "es" and bool(body47),
              f"outcome={p47['outcome']} lang={p47.get('language')}")
        check("AC-12 every draft has the QWELL and opt-out lines",
              all(has_required_lines(x["body"]) for x in drafts.values()), f"{len(drafts)} drafts")
        outcomes = {}
        for p in people.values():
            outcomes[p["outcome"]] = outcomes.get(p["outcome"], 0) + 1
        failed = [(k, p.get("check_failed")) for k, p in people.items() if p.get("check_failed")]
        print("      outcomes:", outcomes)
        print("      code checks that sent a decision to a person:", failed[:8])
        hints = [(k, p["possible_match"]) for k, p in people.items() if p.get("possible_match")]
        print("      not-a-fit drafts carrying a possible-match hint:", hints)

        g = gifts.add_notice(st, NOTICE)["gift"]
        gifts.approve_row(st, g["key"], {})
        ty = gifts.draft_thank_you(claude, g)
        check("AC-18 thank-you names the purpose and has the required lines",
              ty["names_purpose"] and ty["required_lines"])
        print("      thank-you:", json.dumps(ty["body"])[:500])

        runs = store.load()["runs"]
        tin = sum(r["input_tokens"] for r in runs)
        tout = sum(r["output_tokens"] for r in runs)
        cost = sum(r["cost_usd"] for r in runs)
        print(f"      model {h.app.settings['model']}: {len(runs)} calls, {tin} in / {tout} out, ${cost:.4f}")
        keep = Path(__file__).resolve().parents[1] / "state" / "live_intake_state.json"
        keep.parent.mkdir(exist_ok=True)
        keep.write_text(Path(store.path).read_text())
        print("      state kept for review:", keep.relative_to(Path.cwd()) if keep.is_relative_to(Path.cwd()) else keep)
        tmp.cleanup()
    finally:
        h.close()
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
