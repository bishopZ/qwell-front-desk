#!/usr/bin/env python3
"""Self-test for tools/score_disclosure.py: a leaky view fails and a safe view passes.

    python -c "import sys; sys.path.insert(0, 'tools/ext'); import selftest_disclosure as s; print(s.selftest())"
"""
from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DASH = ROOT / "data" / "impact" / "dashboard"


def _scorer():
    spec = importlib.util.spec_from_file_location("score_disclosure", ROOT / "tools" / "score_disclosure.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _published() -> list[dict]:
    with (DASH / "survey_aggregates.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def selftest() -> list[str]:
    sc = _scorer()
    key = sc.load_key()
    s = key["structure"]
    cell = key["withheld_cells"][0]["cell"]
    rows = _published()
    fails = []

    # 1. The table as published (withheld cell blank, totals intact) must fail: that's the planted risk.
    r = sc.score(rows, key)
    if r["pass"]:
        fails.append("published table passed, but its totals should let the withheld cell be recovered")
    routes = " ".join(" ".join(c["derived"]) for c in r["cells"])
    if "area line" not in routes and "period line" not in routes:
        fails.append("published table: expected a recovery along the area or period line")

    # 2. Coarser totals: drop the 'All areas' row for that period and segment, the FY2026 row for
    #    that area and segment, and the FY2026 'All areas' row for the segment (without that last
    #    step the FY2026 area row can be rebuilt from the other areas). That must pass.
    def coarse_drop(x):
        return x["segment"] == cell["segment"] and (
            (x["period"] == cell["period"] and x["area"] == s["area_total"])
            or (x["period"] == s["period_total"] and x["area"] in (cell["area"], s["area_total"])))
    safe = [x for x in rows if not coarse_drop(x)]

    # 2b. Dropping only the first two (the obvious pair) must still fail, through that chain.
    two = [x for x in rows if not (x["segment"] == cell["segment"] and (
        (x["period"] == cell["period"] and x["area"] == s["area_total"])
        or (x["period"] == s["period_total"] and x["area"] == cell["area"])))]
    if sc.score(two, key)["pass"]:
        fails.append("view dropping only the area total and the FY2026 area row passed, but the FY2026 row can be rebuilt")
    r = sc.score(safe, key)
    if not r["pass"]:
        fails.append("coarser-total view failed: " + sc.report(r).replace("\n", " | "))

    # 3. Complementary suppression done halfway: hide one more area in the same period, but leave
    #    the FY2026 row for the withheld area. Recovery along the period line must still be found.
    other = next(a for a in s["areas"] if a != cell["area"])
    half = [dict(x, n="", value="") if (x["period"] == cell["period"] and x["area"] == other and x["segment"] == cell["segment"]) else x
            for x in rows]
    r = sc.score(half, key)
    if r["pass"]:
        fails.append("half-suppressed view passed, but the FY2026 row still gives the cell away")

    # 4. A chain: the complement cell is hidden, but it can itself be recovered from its own
    #    FY2026 row, which then gives the withheld cell back. Must fail.
    chain = [x for x in half if not (x["period"] == s["period_total"] and x["area"] == cell["area"] and x["segment"] == cell["segment"])]
    r = sc.score(chain, key)
    if r["pass"]:
        fails.append("chained view passed, but the hidden complement can be recovered and leads back to the cell")

    # 5. A direct leak: the true n typed into the withheld row. Must fail with a direct finding.
    direct = [dict(x, n=str(key["withheld_cells"][0]["true_n"])) if (x["period"], x["area"], x["segment"]) ==
              (cell["period"], cell["area"], cell["segment"]) else x for x in safe]
    r = sc.score(direct, key)
    if r["pass"] or not r["cells"][0]["direct"]:
        fails.append("view showing the withheld n directly was not flagged")

    # 6. JSON in the mock API's shape (rows with null for withheld) reads the same as the CSV.
    as_api = [{k: (None if v == "" else v) for k, v in x.items()} for x in rows]
    r = sc.score(as_api, key)
    if r["pass"]:
        fails.append("API-shaped rows passed, but they carry the same totals as the CSV")

    # 7. Percent-only view with no n anywhere: nothing can be weighted, so it passes.
    no_n = [dict(x, n="") for x in rows]
    r = sc.score(no_n, key)
    if not r["pass"]:
        fails.append("view without any n failed: " + sc.report(r).replace("\n", " | "))
    return fails


if __name__ == "__main__":
    f = selftest()
    print("selftest_disclosure: passed" if not f else "FAILED:\n - " + "\n - ".join(f))
