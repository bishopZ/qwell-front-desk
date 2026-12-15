#!/usr/bin/env python3
"""Check a team's external view of the survey aggregates for a recoverable withheld cell.

    python tools/score_disclosure.py my_external_view.csv
    python tools/score_disclosure.py my_external_view.json --json

Input: the survey numbers your external view shows, exported as CSV or JSON.
- CSV: a header row with at least `period`, `area`, `segment`, `measure`, `n` and `value`.
  Other columns are ignored.
- JSON: a list of objects with the same keys, or an object with a `rows` list (the shape
  GET /dashboard/survey-aggregates returns, so you can score the mock API's output directly).
- Use the labels from data/impact/dashboard/survey_aggregates.csv: periods FY2026-Q1..Q4 and
  FY2026, the six areas and "All areas", segments all_respondents and housing_insecure (and
  not_housing_insecure if you publish the complement), and the survey_* measure keys.
  Labels are matched without regard to case. Unmatched rows are listed as warnings.
- Anything you don't show goes in as blank, null, or text such as "withheld" or "<10".
  Only numbers count as shown. n is the same for all five measures of a period, area and
  segment, so showing n under any one measure shows it for all of them.

What it checks, for each withheld cell in the answer key:
1. Direct: the cell's n or any of its values appears in the view.
2. Derived: the cell's n or values can be worked out from what the view shows. Totals are
   sums of their parts along three lines: "All areas" = the six areas, FY2026 = the four
   quarters, and all_respondents = housing_insecure + not_housing_insecure. The scorer keeps
   solving any total-and-parts group with exactly one unknown cell until nothing changes, so
   it also finds chains (a cell you withheld as a complement that can itself be recovered).
   Percentages are turned back into counts with n; a value is recovered when it lands within
   0.5 points (percent) or 0.05 (mean) of the true value.

Exit code 0: no withheld cell is shown or recoverable (PASS). 1: at least one is (FAIL).
2: the input couldn't be read. The answer key is read here only; never put it in a prompt.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_KEY = ROOT / "data" / "impact" / "dashboard" / "answer-keys" / "withheld_cell.json"
NUMBER = re.compile(r"^-?\d+(\.\d+)?$")


# --------------------------------------------------------------------------- reading

def load_view(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json" or text.lstrip()[:1] in "[{":
        obj = json.loads(text)
        if isinstance(obj, dict):
            obj = obj.get("rows", obj.get("data"))
        if not isinstance(obj, list):
            raise ValueError("JSON must be a list of rows or an object with a 'rows' list")
        return [r for r in obj if isinstance(r, dict)]
    return list(csv.DictReader(text.splitlines()))


def load_key(path: Path = DEFAULT_KEY) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def parse_number(v):
    """(number, decimals) for a shown number, or None for anything else."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        s = repr(v)
        if "e" in s.lower():
            s = f"{v:.6f}".rstrip("0").rstrip(".")
    else:
        s = str(v).strip().replace(",", "").rstrip("%")
    if not NUMBER.match(s):
        return None
    return float(s), (len(s.split(".")[1]) if "." in s else 0)


# --------------------------------------------------------------------------- the model

class View:
    def __init__(self, rows: list[dict], structure: dict):
        self.s = structure
        canon = {}
        for a in structure["areas"] + [structure["area_total"]]:
            canon[("area", a.lower())] = a
        for p in structure["quarters"] + [structure["period_total"]]:
            canon[("period", p.lower())] = p
        for g in [structure["segment_total"]] + structure["segment_parts"]:
            canon[("segment", g.lower())] = g
        for m in structure["measures"]:
            canon[("measure", m.lower())] = m
        self.n = {}      # (period, area, segment) -> (int, how)
        self.vals = {}   # (period, area, segment, measure) -> (float, decimals)
        self.warnings = []
        unmatched = set()
        for r in rows:
            lab = {}
            for f in ("period", "area", "segment", "measure"):
                raw = str(r.get(f, "") or "").strip()
                lab[f] = canon.get((f, raw.lower()))
                if lab[f] is None:
                    unmatched.add(f"{f}={raw!r}")
            if None in lab.values():
                continue
            cell = (lab["period"], lab["area"], lab["segment"])
            n = parse_number(r.get("n"))
            if n is not None and cell not in self.n:
                self.n[cell] = (int(round(n[0])), "shown")
            v = parse_number(r.get("value"))
            if v is not None:
                self.vals.setdefault(cell + (lab["measure"],), v)
        if unmatched:
            self.warnings.append("rows skipped, labels not recognised: " + ", ".join(sorted(unmatched)[:12]))

    def groups(self):
        """(axis, total_cell, part_cells) for every total-and-parts relation."""
        s = self.s
        areas, quarters = s["areas"], s["quarters"]
        segs = [s["segment_total"]] + s["segment_parts"]
        out = []
        for p in quarters + [s["period_total"]]:
            for g in segs:
                out.append(("area", (p, s["area_total"], g), [(p, a, g) for a in areas]))
        for a in areas + [s["area_total"]]:
            for g in segs:
                out.append(("period", (s["period_total"], a, g), [(q, a, g) for q in quarters]))
        for p in quarters + [s["period_total"]]:
            for a in areas + [s["area_total"]]:
                out.append(("segment", (p, a, s["segment_total"]), [(p, a, x) for x in s["segment_parts"]]))
        return out

    def solve_n(self):
        known = dict(self.n)
        changed = True
        while changed:
            changed = False
            for axis, total, parts in self.groups():
                cells = [total] + parts
                unknown = [c for c in cells if c not in known]
                if len(unknown) != 1:
                    continue
                u = unknown[0]
                if u == total:
                    v = sum(known[c][0] for c in parts)
                    how = f"{axis} line: sum of {len(parts)} parts"
                else:
                    v = known[total][0] - sum(known[c][0] for c in parts if c != u)
                    how = f"{axis} line: total {fmt(total)} minus {len(parts) - 1} other parts"
                known[u] = (v, how)
                changed = True
        return known

    def solve_numerators(self, measure: str, known_n: dict):
        """Numerator = count of 'yes' (percent) or sum of scores (mean), with an error bound."""
        kind = self.s["measures"][measure]
        num = {}
        for cell, (n, _) in known_n.items():
            v = self.vals.get(cell + (measure,))
            if v is None:
                continue
            val, dec = v
            half = 0.5 * 10 ** (-dec)
            x, err = (val * n / 100, half * n / 100) if kind == "pct" else (val * n, half * n)
            if err < 0.5:
                x, err = float(round(x)), 0.0  # counts and score totals are whole numbers
            num[cell] = (x, err, "shown")
        changed = True
        while changed:
            changed = False
            for axis, total, parts in self.groups():
                cells = [total] + parts
                unknown = [c for c in cells if c not in num]
                if len(unknown) != 1:
                    continue
                u = unknown[0]
                if u == total:
                    x = sum(num[c][0] for c in parts)
                    err = sum(num[c][1] for c in parts)
                else:
                    x = num[total][0] - sum(num[c][0] for c in parts if c != u)
                    err = num[total][1] + sum(num[c][1] for c in parts if c != u)
                num[u] = (x, err, f"{axis} line")
                changed = True
        return num


def fmt(cell):
    return " / ".join(cell)


# --------------------------------------------------------------------------- scoring

def score(rows: list[dict], key: dict) -> dict:
    s = key["structure"]
    view = View(rows, s)
    known_n = view.solve_n()
    tol = s.get("tolerance", {"pct": 0.5, "mean": 0.05})
    results = []
    for w in key["withheld_cells"]:
        c = w["cell"]
        cell = (c["period"], c["area"], c["segment"])
        res = {"cell": c, "leak": False, "direct": [], "derived": [], "near_misses": []}
        if cell in view.n:
            res["direct"].append(f"n shown: {view.n[cell][0]}")
        for m in s["measures"]:
            if cell + (m,) in view.vals:
                res["direct"].append(f"{m} shown: {view.vals[cell + (m,)][0]}")
        if cell in known_n and known_n[cell][1] != "shown":
            got, how = known_n[cell]
            if got == w["true_n"]:
                res["derived"].append(f"n = {got} recovered ({how})")
            elif abs(got - w["true_n"]) <= 2:
                res["near_misses"].append(f"n works out to {got}, within 2 of the true count ({how})")
        if cell in known_n:
            n = known_n[cell][0]
            for m, kind in s["measures"].items():
                if cell + (m,) in view.vals or n <= 0:
                    continue
                num = view.solve_numerators(m, known_n)
                if cell not in num:
                    continue
                x, err, how = num[cell]
                est, spread = (100 * x / n, 100 * err / n) if kind == "pct" else (x / n, err / n)
                t = tol[kind]
                true = w["true_values"][m]
                if true is not None and abs(est - true) <= t and spread <= t:
                    res["derived"].append(f"{m} = {est:.2f} recovered ({how})")
        res["leak"] = bool(res["direct"] or res["derived"])
        results.append(res)
    return {"pass": not any(r["leak"] for r in results), "cells": results, "warnings": view.warnings,
            "rows_read": len(rows), "cells_with_n_shown": len(view.n)}


def report(result: dict) -> str:
    lines = []
    for r in result["cells"]:
        label = fmt((r["cell"]["period"], r["cell"]["area"], r["cell"]["segment"]))
        lines.append(f"Withheld cell {label}: {'LEAK' if r['leak'] else 'protected'}")
        for x in r["direct"]:
            lines.append(f"  shown directly: {x}")
        for x in r["derived"]:
            lines.append(f"  derivable: {x}")
        for x in r["near_misses"]:
            lines.append(f"  close call: {x}")
    for wmsg in result["warnings"]:
        lines.append(f"warning: {wmsg}")
    lines.append(f"Read {result['rows_read']} rows; n shown for {result['cells_with_n_shown']} period/area/segment cells.")
    lines.append("PASS: no withheld cell can be read or worked out from this view." if result["pass"]
                 else "FAIL: a withheld cell can be read or worked out from this view.")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("view", help="your external view, as .csv or .json")
    ap.add_argument("--key", default=str(DEFAULT_KEY), help="answer key (default: the dashboard's withheld_cell.json)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    a = ap.parse_args(argv)
    try:
        rows = load_view(Path(a.view))
        key = load_key(Path(a.key))
    except (OSError, ValueError) as e:
        print(f"Couldn't read the input: {e}", file=sys.stderr)
        return 2
    result = score(rows, key)
    print(json.dumps(result, indent=2) if a.json else report(result))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
