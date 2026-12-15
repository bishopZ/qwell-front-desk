"""Live check for Tasks 7 and 8 on the real model (a fraction of a cent):

    python -m frontdesk.tests.live_onboarding

Starts a private mock API, puts Alex in the store as welcomed on Nov 2, then
walks the clock through Alex's weeks. Checks what the model reads from each
email (AC-15, AC-16, the survey rule, the tax summary request) and prints the
smaller-task draft for a person to read. Nothing is sent."""

import json
import sys
import tempfile
from pathlib import Path

from frontdesk import settings as settings_mod
from frontdesk.claude import Claude
from frontdesk.jobs.onboarding import DO_NOT_STORE, Onboarding
from frontdesk.store import Store
from frontdesk.tests.helpers import Harness


def main():
    h = Harness(mock_port=8821, app_port=8822, fake_client=None)
    tmp = tempfile.TemporaryDirectory()
    try:
        cfg = settings_mod.load()
        cfg["mock_api"] = h.mock.base
        store = Store(Path(tmp.name) / "state.json")
        store.update(lambda st: st["people"].update({"SU-ALEX": {
            "signup_ids": ["SU-ALEX"], "first_name": "Alex", "outcome": "move_forward", "language": "en",
            "minutes_per_week": 40, "remote_only": False, "opp_id": "OPP-101", "onboarding_by_front_desk": True,
            "steps": {"welcome_reply": "2026-11-02", "first_task_offered": "2026-11-02"}}}))
        claude = Claude(cfg, store=store, error_log=Path(tmp.name) / "errors.log", clock=lambda: h.mock.clock()["now"])
        job = Onboarding(h.mock, claude, store, cfg)
        checks = []
        for jump in ("availability_drop", "appeals_paused", "event_day", "tax_summary_request"):
            h.mock.post("/clock/advance", {"to": jump})
            r = job.run()
            st = store.load()
            alex = st["people"]["SU-ALEX"]
            print(f"\n== {jump}: {r}")
            for mid, rec in sorted(st["inbox"].items()):
                if rec.get("_printed"):
                    continue
                print(f"  {mid}: changes={rec['changes']} needs_person={rec['needs_person']} summary={rec['summary']!r}")
            store.update(lambda s: [rec.update(_printed=True) for rec in s["inbox"].values()])
            if jump == "availability_drop":
                checks.append(("AC-15 minutes now 15", alex.get("minutes_per_week") == 15))
                nxt = [d for d in st["drafts"].values() if d.get("kind") == "next_task"]
                opps = {o["opp_id"]: o for o in h.mock.get("/org/opportunities")}
                checks.append(("AC-15 next task 15 minutes or less",
                               len(nxt) == 1 and opps[nxt[0]["opp_id"]]["minutes_needed"] <= 15))
                if nxt:
                    print(f"\n  next task draft ({nxt[0]['opp_id']}):\n  " + nxt[0]["body"].replace("\n", "\n  "))
            if jump == "appeals_paused":
                checks.append(("AC-16 fundraising appeals paused", "fundraising_appeals" in alex.get("paused_purposes", [])))
                checks.append(("AC-16 program updates not paused", "program_updates" not in alex.get("paused_purposes", [])))
            if jump == "event_day":
                rec = st["inbox"].get("AX-15", {})
                dump = json.dumps({"people": st["people"], "inbox": st["inbox"]}).lower()
                checks.append(("Survey mention not stored", rec.get("changes") == {} and
                               not any(w in dump for w in ("survey", "wellbeing", "greater"))))
                checks.append(("Survey mention needs no person", not rec.get("needs_person")))
            if jump == "tax_summary_request":
                checks.append(("Tax summary request goes to a person", bool(st["inbox"].get("AX-20", {}).get("needs_person"))))
                checks.append(("Still 15 minutes after AX-19", alex.get("minutes_per_week") == 15))
        runs = [x for x in store.load()["runs"] if x["job"] == "onboarding"]
        print(f"\nCalls: {len(runs)}, tokens {sum(x['input_tokens'] for x in runs)} in / "
              f"{sum(x['output_tokens'] for x in runs)} out, ${sum(x['cost_usd'] for x in runs):.4f} on {cfg['model']}")
        for name, ok in checks:
            print(("PASS " if ok else "FAIL ") + name)
        return 0 if all(ok for _, ok in checks) else 1
    finally:
        h.close()
        tmp.cleanup()


if __name__ == "__main__":
    sys.exit(main())
