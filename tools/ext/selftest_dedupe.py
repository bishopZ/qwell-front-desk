#!/usr/bin/env python3
"""Self-test for tools/score_dedupe.py: the right flags pass, and each kind of mistake fails.

    python -c "import sys; sys.path.insert(0, 'tools/ext'); import selftest_dedupe as s; print(s.selftest())"
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _scorer():
    spec = importlib.util.spec_from_file_location("score_dedupe", ROOT / "tools" / "score_dedupe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def selftest() -> list[str]:
    sc = _scorer()
    rows, groups = sc.load_key()
    fails = []
    if len(groups) != 2:
        fails.append(f"dedupe: expected 2 duplicate groups in the key, found {len(groups)}")
        return fails

    def flag(t):
        return {"platform": t[0], "platform_id": t[1], "file_line": str(t[2])}

    right = [flag(sorted(g, key=lambda t: t[2])[-1]) for g in groups]
    if not sc.score(right)[0]:
        fails.append("dedupe: one flag per duplicate group should pass")
    if sc.score([])[0]:
        fails.append("dedupe: flagging nothing should fail")
    if sc.score(right[:1])[0]:
        fails.append("dedupe: missing a duplicate should fail")
    both = right + [flag(sorted(groups[0], key=lambda t: t[2])[0])]
    if sc.score(both)[0]:
        fails.append("dedupe: flagging every copy of a gift should fail")
    in_groups = set().union(*groups)
    clean = next(r for r in rows if (r["platform"], r["platform_id"], int(r["file_line"])) not in in_groups)
    if sc.score(right + [{"platform": clean["platform"], "platform_id": clean["platform_id"]}])[0]:
        fails.append("dedupe: flagging a separate gift should fail")
    return fails
