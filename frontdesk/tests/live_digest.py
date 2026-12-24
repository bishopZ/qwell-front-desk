"""Live check for Task 9 on the real model (well under a cent):

    python -m frontdesk.tests.live_digest

Starts a private mock API at event day, fills the queue with the stand-in model,
then has the real model write the digest's opening sentences three times and
prints them for a person to
read beside the numbers. Passes if at least one is kept; a dropped one is the
number check doing its job. Nothing is sent."""

import sys
from pathlib import Path

from frontdesk import settings as settings_mod
from frontdesk.claude import Claude
from frontdesk.jobs import digest, reporting
from frontdesk.tests.fakes import FakeClient
from frontdesk.tests.helpers import Harness
from frontdesk.tests.test_intake import scripted


def main():
    h = Harness(mock_port=8841, app_port=8842, fake_client=FakeClient(reply=scripted))
    try:
        cfg = settings_mod.load()
        store = h.app.store
        claude = Claude(cfg, store=store, error_log=Path(h.tmp.name) / "errors.log", clock=lambda: h.mock.clock()["now"])
        h.post("/api/clock/advance", {"to": "event_day"})
        h.post("/api/run", {})
        before = len(store.load()["runs"])
        kept = 0
        for n in range(3):
            st = store.load()
            board = reporting.board(st, h.mock.get("/org/signups"), h.mock.get("/org/opportunities"))
            g = digest.write_prose(st, h.mock, board, claude, store)
            if n == 0:
                for k, v in digest.facts_for(g).items():
                    print(f"  {k}: {v}")
            print(f"\n{n + 1}. " + (f"KEPT: {g['prose']}" if g["prose"] else f"DROPPED: {g['prose_note']}"))
            kept += bool(g["prose"])
        runs = store.load()["runs"][before:]
        print(f"\nCalls: {len(runs)}, {sum(x['input_tokens'] for x in runs)} in / {sum(x['output_tokens'] for x in runs)} out, "
              f"${sum(x['cost_usd'] for x in runs):.4f} on {cfg['model']}")
        print(("PASS" if kept else "FAIL") + f" ({kept} of 3 kept)")
        return 0 if kept else 1
    finally:
        h.close()


if __name__ == "__main__":
    sys.exit(main())
